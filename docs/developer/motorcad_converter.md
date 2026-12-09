# The Motor-CAD converter

The converter between Motor-CAD and pyleecan (`pyleecan.interfaces.motorcad`), written to be reused for another
software. Its use: [Convert a Motor-CAD machine](../how_to/motorcad.md).

## The dictionary of the file

A `.mot` file is made of sections, a title in brackets followed by values:

```
[Dimensions]
Stator_Lam_Dia=130
Stator_Bore=80
Airgap=1

[Design_Options]
BPM_Rotor=Surface_Radial
Top_Bar=Round
Bottom_Bar=Rectangular
```

The converter first reads it into a dictionary of dictionaries, by section:

```{code-block} python
other_dict = {
    "[Dimensions]": {"Stator_Lam_Dia": 130, "Stator_Bore": 80, "Airgap": 1},
    "[Design_Options]": {"BPM_Rotor": "Surface_Radial", "Top_Bar": "Round", "Bottom_Bar": "Rectangular"},
}
```

and a dictionary of the units of its values, with which the rules convert them (pyleecan stores every value in SI
units). The rules only know these dictionaries: the converter of another software reads its files into the same
structure.

## The classes

`Convert` holds the variables of a conversion and its general methods, reusable by another converter; `ConvertMC`
adds the methods specific to Motor-CAD.

![](images/UML_convert.png)

## The rules

Each parameter converted is a rule, linking one or several parameters of both software. The converter first goes
through the machine (or the dictionary) to make the list of the rules needed, then runs them. Each rule converts in
both directions: `convert_to_P` (the other software to pyleecan) and `convert_to_other` (pyleecan to the other
software).

- `Rule` (abstract): reads and writes a value in the dictionary or in the machine, converting its unit with the unit
  dictionary.
- `RuleSimple`: one parameter of pyleecan for one parameter of the other software, with a scaling factor (1 by
  default): Motor-CAD gives diameters in mm where pyleecan uses radii in m.
- `RuleEquation`: one parameter of each, related by an equation using other parameters of both, already defined. The
  parameter of Motor-CAD is `y`, the one of pyleecan `x`, the others `a`, `b`, `c`...: the radius of the rotor `x` from
  the diameter of the stator bore `y` and the airgap `a` is `y / 2 - a = x`.
- `RuleComplex`: any other case, by the functions of a file (`fct_name`) holding `other_to_P` and `P_to_other`; as few
  as possible, to keep the converter readable.

![](images/UML_rules.png)

## The steps

The converter follows the steps of the graphical interface, in order; a step is not specific to a lamination
(stator or rotor), so that its code is shared:

![](images/Selection_machine.png)

![](images/Machine_dimension.png)

1. Read the file of the other software into its dictionary.
2. Select the rules and the classes of pyleecan: the methods `select_...` (in `Convert`) add the rules needed and call
   the next selections, from the classes of pyleecan (`isinstance(slot, SlotW11)`) so that they are reusable; methods
   specific to Motor-CAD (in `ConvertMC`) make these choices possible. Converting an IPMSM selects its machine type,
   then its notches, its slots, its holes...
3. Run the rules in their order, to set the properties of the machine (or the values of the dictionary, the other
   way round).

![](images/schematics_architecture_converter.png)

At the end of the selection the machine has the right classes (an IPMSM with a `SlotW21` on the stator and a `HoleM50`
on the rotor), without their dimensions yet; the rules of the list (`rules_list`) then set them. The structure of a
conversion from a Motor-CAD file to a pyleecan machine:

![](images/Architecture_Converter.png)

## Both directions

The converter works the same way in both directions: only the direction of the rules changes. The conversion of a
pyleecan machine to Motor-CAD is mostly written, not finished.

![](images/convert_mot_to_dict.png)

The files of the converter by class:

![](images/structure_converter.png)
