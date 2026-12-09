# Convert a Motor-CAD machine

A Motor-CAD file (`.mot`) of an IPMSM, SPMSM, SCIM or WRSM converts to a pyleecan machine (the extra `motorcad`:
`pip install pyleecan[motorcad]`). In the graphical interface, open the `.mot` file as a `.json` file of a machine;
in a script:

```{code-block} python
from pyleecan.interfaces.motorcad import ConvertMC

# Convert the Motor-CAD file to a pyleecan machine, then save it
machine = ConvertMC().convert_to_P("path/to/my_machine.mot")
machine.save("my_machine.json")
```

The conversion may approximate a shape or ignore a feature: its log says what was converted to what, approximated or
not converted. For instance:

```
INFO: Conversion file .mot into dict
INFO: Conversion SYNC into MachineWRSM
INFO: Conversion Parallel_Tooth into SlotW11
INFO: Conversion AWG_Table into CondType12
INFO: Conversion Sync_Salient_Pole into SlotW62
DEBUG: No duct to convert at Rotor
INFO: skew, not implemented
INFO: End of conversion, obj machine is create
```

The other direction, a pyleecan machine to the dictionary of a Motor-CAD file (`ConvertMC().convert_to_other(machine)`),
is mostly written but not finished. How the converter works, to extend it or write the one of another software:
[the Motor-CAD converter](../developer/motorcad_converter.md).
