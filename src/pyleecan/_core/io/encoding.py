"""JSON encoding of the Pyleecan objects, exact for every value.

What JSON does not have is written with a marker:

- ``{"__float__": "nan"}``: not finite float,
- ``{"__complex__": "1+2j"}``: complex,
- ``{"__int__": "..."}``: integer of more than 64 bits,
- ``{"__array__": "<f8", "shape": [2, 2], "data": ...}``: array, data being the list of its
  values, or a base64 text above ``MAX_LIST`` values,
- ``{"__tuple__": [...]}``, ``{"__items__": [[key, value], ...]}``: tuple, dict whose keys
  are not all texts,
- ``{"__function__": "lambda ..."}``: function given by its source.

In a file (``pack_arrays``, format 3), the base64 arrays are stored once each in the table ``"__arrays__"`` at the
end of the file, compressed with zlib: ``{"__array__": "<f8", "shape": [2, 1000], "ref": 0}`` reads the block 0
(the same mesh in every simulation of a look-up table is written once).

An object is ``{"__class__": "SlotW10", "W0": ..., ...}``. Other values (functions without
source, VTK meshes...) can't be saved: None, with a warning.
"""

import hashlib
import math
import zlib
from base64 import b64decode, b64encode
from logging import getLogger

import numpy as np

from pyleecan._core.base import PyleecanBase
from pyleecan._core.functions import SourceFunction

MAX_LIST = 1000
"""Number of values above which an array is written in base64"""

FORMAT = 3
"""Version of the format ("__format__" of the files): 3 with the table of the arrays (``pack_arrays``)"""

ARRAYS = "__arrays__"
"""Key of the table of the arrays of a file: the zlib-compressed bytes of each array, in base64"""

_INT64 = (-(2**63), 2**64 - 1)
"""Smallest and largest integers of the numpy arrays read from a file (int64, uint64)"""


def object_data(obj):
    """Values of the fields of an object, with its class ({name in the files: value})."""
    data = {"__class__": type(obj).__name__}
    for name, info in type(obj).model_fields.items():
        extra = info.json_schema_extra
        if isinstance(extra, dict) and extra.get("as_dict") in ("1", "2"):
            continue  # Not saved
        data[info.alias or name] = getattr(obj, name)
    return data


def encode(value):
    """JSON value (dict, list, str, number...) of a Pyleecan object or of any value."""
    if value is None or isinstance(value, (bool, str)):
        return value
    if isinstance(value, np.ndarray):
        return _encode_array(value)
    if isinstance(value, np.generic):
        return encode(value.item())
    if isinstance(value, float):
        return value if math.isfinite(value) else {"__float__": repr(float(value))}
    if isinstance(value, int):
        if _INT64[0] <= value <= _INT64[1]:
            return int(value)
        return {"__int__": str(value)}
    if isinstance(value, complex):
        return {"__complex__": repr(value).strip("()")}
    if isinstance(value, list):
        return [encode(item) for item in value]
    if isinstance(value, tuple):
        return {"__tuple__": [encode(item) for item in value]}
    if isinstance(value, dict):
        if all(type(key) is str and key not in _DECODERS for key in value):
            return {key: encode(item) for key, item in value.items()}
        items = [[encode(key), encode(item)] for key, item in value.items()]
        return {"__items__": items}
    if isinstance(value, PyleecanBase):
        return {key: encode(item) for key, item in object_data(value).items()}
    if isinstance(value, SourceFunction):
        return {"__function__": value.source}
    if hasattr(value, "model_dump"):  # FEMM handler
        return value.model_dump()
    getLogger("Pyleecan").warning(
        "A %s can not be saved: replaced by None", type(value).__name__
    )
    return None


def pack_arrays(data):
    """Data of a file with its base64 arrays in a table (``ARRAYS``).

    Each array stored once, compressed with zlib, a reference in its places.

    Parameters
    ----------
    data : dict
        Data of the file (``encode``, with its header)

    Returns
    -------
    data : dict
        Data with the references and the table at the end (unchanged without base64 array)
    """
    blocks = []
    index_of = {}  # Digest of the bytes of an array -> its index in the table

    def pack(value):
        """Value with its base64 arrays replaced by references."""
        if isinstance(value, list):
            return [pack(item) for item in value]
        if not isinstance(value, dict):
            return value
        if "__array__" in value and isinstance(value.get("data"), str):
            # Store the bytes of the array once, a reference in its place
            raw = b64decode(value["data"])
            digest = hashlib.blake2b(raw, digest_size=16).digest()
            if digest not in index_of:
                index_of[digest] = len(blocks)
                blocks.append(b64encode(zlib.compress(raw)).decode("ascii"))
            return {
                "__array__": value["__array__"],
                "shape": value["shape"],
                "ref": index_of[digest],
            }
        return {key: pack(item) for key, item in value.items()}

    packed = pack(data)
    if blocks:
        packed[ARRAYS] = blocks
    return packed


def _encode_array(array):
    data = {"__array__": array.dtype.str, "shape": list(array.shape)}
    if array.dtype.hasobject or array.dtype.names is not None:
        # dtype.str does not describe the records; objects are encoded one by one
        data["__array__"] = "|O"
        data["data"] = [encode(item) for item in array.ravel().tolist()]
    elif array.size > MAX_LIST:
        data["data"] = b64encode(array.tobytes(order="C")).decode("ascii")
    elif array.dtype.kind in "biuU":
        data["data"] = array.ravel().tolist()
    elif array.dtype.kind in "fc" and array.dtype.itemsize <= 16:
        data["data"] = [
            item
            if type(item) is float and math.isfinite(item)
            else repr(item).strip("()")
            for item in array.ravel().tolist()
        ]
    else:
        data["data"] = b64encode(array.tobytes(order="C")).decode("ascii")
    return data


def _decode_array(data):
    dtype, shape, values = np.dtype(data["__array__"]), data["shape"], data["data"]
    if isinstance(values, bytes):
        # Block of the table of the arrays (copied: each array its own)
        return np.frombuffer(values, dtype=dtype).reshape(shape).copy()
    if isinstance(values, str):
        return np.frombuffer(b64decode(values), dtype=dtype).reshape(shape).copy()
    if dtype.hasobject:
        array = np.empty(len(values), dtype=object)
        for index, value in enumerate(values):
            array[index] = decode(value)
        return array.reshape(shape)
    if dtype.kind in "fc":
        convert = float if dtype.kind == "f" else complex
        values = [convert(item) for item in values]
    return np.array(values, dtype=dtype).reshape(shape)


_DECODERS = {
    "__float__": lambda data: float(data["__float__"]),
    "__int__": lambda data: int(data["__int__"]),
    "__complex__": lambda data: complex(data["__complex__"]),
    "__array__": _decode_array,
    "__tuple__": lambda data: tuple(decode(data["__tuple__"])),
    "__items__": lambda data: {
        decode(key): decode(value) for key, value in data["__items__"]
    },
    "__function__": lambda data: SourceFunction(data["__function__"]),
}
"""{key of a JSON object: function giving the Python value of the object}"""


def decode(value):
    """Value of a JSON value; the objects stay dicts with their "__class__"."""
    if isinstance(value, list):
        return [
            decode(item) if isinstance(item, (dict, list)) else item for item in value
        ]
    if isinstance(value, dict):
        if ARRAYS in value:
            # Arrays of the file read from its table
            value = _unpack_arrays(value)
        if not _DECODERS.keys().isdisjoint(value):
            for marker, decoder in _DECODERS.items():
                if marker in value:
                    return decoder(value)
        return {
            key: decode(item) if isinstance(item, (dict, list)) else item
            for key, item in value.items()
        }
    return value


def _unpack_arrays(data):
    """Data of a file with the references to its table of arrays replaced by the bytes of the arrays."""
    data = dict(data)
    blocks = data.pop(ARRAYS)
    raw = [None] * len(blocks)  # Decompressed once, on first use

    def unpack(value):
        """Value with the references replaced by the bytes of their block."""
        if isinstance(value, list):
            return [unpack(item) for item in value]
        if not isinstance(value, dict):
            return value
        if "__array__" in value and "ref" in value:
            index = value["ref"]
            if raw[index] is None:
                raw[index] = zlib.decompress(b64decode(blocks[index]))
            return {
                "__array__": value["__array__"],
                "shape": value["shape"],
                "data": raw[index],
            }
        return {key: unpack(item) for key, item in value.items()}

    return unpack(data)
