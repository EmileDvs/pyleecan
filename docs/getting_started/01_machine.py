import marimo

__generated_with = "0.26.1"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo

    return (mo,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Define a machine

    Pyleecan models the 2D radial flux machines: surface or interior permanent magnet machines (SPMSM, IPMSM),
    synchronous reluctance machines (SynRM), squirrel cage and doubly fed induction machines (SCIM, DFIM), wound rotor
    and salient pole synchronous machines (WRSM), switched reluctance machines (SRM), and machines of more than two
    laminations (`MachineUD`).

    A machine is defined in the graphical interface or in a script. This notebook loads a machine of the library, then
    defines the same machine in a script: the **Toyota Prius 2004**, an interior magnet machine with a distributed
    winding [1]. It ends with what a script can add: more laminations, ventilation ducts, notches, bore shapes.

    Run it from the terminal with `uv run --group notebook marimo edit docs/getting_started/01_machine.py`.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## The graphical interface

    The interface defines a machine step by step (topology, dimensions, materials, winding), with a help text on each
    field and a drawing of the machine at each step, and saves it in a `.json` file. Start it from a terminal (it needs
    the extra `gui`: `pip install pyleecan[gui]`):

    ```
    pyleecan
    ```

    ## Load a machine

    A saved machine loads with `load`, a machine of the library with `load_machine`. The plot methods return their
    figure (and their axes, for the drawings of the geometry).
    """)
    return


@app.cell
def _():
    import numpy as np

    from pyleecan import USER_DIR, load_machine, load_material

    # Load the Toyota Prius of the library and draw it
    library_machine = load_machine("Toyota_Prius")
    fig_library, _ax = library_machine.plot(is_show_fig=False)
    fig_library
    return USER_DIR, library_machine, load_material, np


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Define the machine in a script

    A machine is made of laminations, each a class: `LamSlotWind` (a lamination with slots holding a winding),
    `LamHole` (with holes, holding magnets or not), `LamSlotMag` (with magnets in slots)... Every value is in SI units;
    the classes check them when they are set. In a notebook, an object is completed in the cell which creates it: the
    cells after it read it.

    ### Materials

    The materials of the library load with `load_material`; a material can also be defined in the script, as the one of
    the magnets. The B(H) curve of a lamination is a two-column table (H [A/m], B [T]).
    """)
    return


@app.cell
def _(load_material):
    from pyleecan.material import Material, MatMagnetics

    # Load the materials of the laminations and of the conductors
    M400_50A = load_material("M400-50A")
    copper = load_material("Copper1")

    # Define the material of the magnets
    magnet_prius = Material(name="Magnet_prius")
    magnet_prius.mag = MatMagnetics(
        mur_lin=1.05,  # Relative permeability
        alpha_Br=-0.001,  # Temperature coefficient of the remanence [1/K]
        Brm20=1.24,  # Remanence at 20 degC [T]
        Wlam=0,  # Sheet thickness (0: not laminated) [m]
    )
    magnet_prius.elec.rho = 1.6e-6  # Resistivity at 20 degC [Ohm.m]
    magnet_prius.struct.rho = 7500.0  # Density [kg/m3]

    # Draw the B(H) curve of the laminations
    fig_BH = M400_50A.mag.plot_BH(is_show_fig=False)
    fig_BH
    return M400_50A, copper, magnet_prius


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Stator

    The lamination, its 48 slots of the shape `SlotW11`, and its winding. The conductor `CondType11` is a form-wound
    conductor of rectangular wires (`CondType12`: a stranded conductor of round wires).
    """)
    return


@app.cell
def _(M400_50A, copper):
    from pyleecan.machine import CondType11, LamSlotWind, Winding
    from pyleecan.slot import SlotW11

    # Millimeter [m]
    mm = 1e-3

    # Define the stator lamination
    stator = LamSlotWind(
        Rint=80.95 * mm,  # Internal radius [m]
        Rext=134.62 * mm,  # External radius [m]
        L1=83.82
        * mm,  # Stack length without the radial ducts, with the insulation between the sheets [m]
        Nrvd=0,  # Number of radial ventilation ducts
        Kf1=0.95,  # Stacking factor of the sheets
        is_internal=False,
        is_stator=True,
        mat_type=M400_50A,
    )

    # Define the slots
    stator.slot = SlotW11(
        Zs=48,  # Number of slots
        H0=1.0 * mm,  # Isthmus height [m]
        H1=0,  # Wedge height [m]
        H2=33.3 * mm,  # Slot height below the wedge [m]
        W0=1.93 * mm,  # Isthmus width [m]
        W1=5 * mm,  # Slot top width [m]
        W2=8 * mm,  # Slot bottom width [m]
        R1=4 * mm,  # Slot bottom radius [m]
    )

    # Define the winding
    stator.winding = Winding(
        qs=3,  # Number of phases
        p=4,  # Number of pole pairs
        Nlayer=1,  # Number of layers per slot
        coil_pitch=0,  # Coil pitch (0: computed)
        Lewout=0,  # Straight length of the conductors outside the lamination before the end winding [m]
        Ntcoil=9,  # Number of turns per coil
        Npcp=1,  # Number of parallel circuits per phase
    )

    # Define the conductor: one rectangular wire per coil
    stator.winding.conductor = CondType11(
        Nwppc_tan=1,  # Number of wires in parallel per coil, tangentially
        Nwppc_rad=1,  # Number of wires in parallel per coil, radially
        Wwire=0.912e-3,  # Wire width without insulation [m]
        Hwire=2e-3,  # Wire height without insulation [m]
        Wins_wire=1e-6,  # Insulation thickness of a wire [m]
        type_winding_shape=0,  # Shape of the end winding (0: hairpin)
        cond_mat=copper,
    )
    return mm, stator


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Each slot shape and each conductor draws its schematic, with the names of its dimensions:
    """)
    return


@app.cell
def _(stator):
    # Draw the schematic of the slot shape
    fig_slot, _ax = stator.slot.plot_schematics(
        is_default=True, is_show_fig=False, lam=stator
    )
    fig_slot
    return


@app.cell
def _(stator):
    # Draw the schematic of the conductor
    fig_conductor, _ax = stator.winding.conductor.plot_schematics(
        is_default=True, is_single=True, is_show_fig=False
    )
    fig_conductor
    return


@app.cell
def _():
    from pyleecan.machine import CondType12

    # Draw the schematic of a stranded conductor
    fig_strands, _ax = CondType12().plot_schematics(
        is_default=True, is_single=False, is_show_fig=False
    )
    fig_strands
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The winding pattern comes from the star of slots ([swat-em](https://swat-em.readthedocs.io)), from the numbers of
    slots, phases, pole pairs and layers and the coil pitch. Its connection matrix has the shape (radial layers,
    tangential layers, slots, phases), each value the number of turns with its sign. A `WindingUD` takes a matrix given
    by hand instead.
    """)
    return


@app.cell
def _(stator):
    # Compute the connection matrix of the winding
    wind_mat = stator.winding.get_connection_mat(lam=stator)
    wind_mat.shape
    return


@app.cell
def _(stator):
    # Draw the winding pattern along the airgap
    fig_winding, _ax = stator.winding.plot_linear(is_show_fig=False, lam=stator)
    fig_winding
    return


@app.cell
def _(stator):
    # Draw the stator with its winding connections
    fig_stator, _ax = stator.plot(
        is_winding_connection=True, is_add_sign=True, is_show_fig=False
    )
    fig_stator
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Rotor

    A `LamHole`, the lamination with holes, with holes of the shape `HoleM50` (a V of two magnets). The holes are a
    list: several layers or kinds of holes are possible. A synchronous reluctance machine uses the same class, with
    holes without magnets.
    """)
    return


@app.cell
def _(M400_50A, magnet_prius, mm, stator):
    from pyleecan.machine import LamHole
    from pyleecan.slot import HoleM50

    # Define the rotor lamination
    rotor = LamHole(
        Rint=55.32 * mm,
        Rext=80.2 * mm,
        L1=stator.L1,
        is_internal=True,
        is_stator=False,
        mat_type=M400_50A,
    )

    # Define its holes
    rotor.hole = [
        HoleM50(
            Zh=8,  # Number of holes
            W0=42.0 * mm,  # Slot opening [m]
            W1=0,  # Tooth width at the bottom of the V [m]
            W2=0,  # Distance from the magnet to the bottom of the V [m]
            W3=14.0 * mm,  # Tooth width at the top of the V [m]
            W4=18.9 * mm,  # Magnet width [m]
            H0=10.96 * mm,  # Slot depth [m]
            H1=1.5 * mm,  # Distance to the bore [m]
            H2=1 * mm,  # Additional depth of the magnet [m]
            H3=6.5 * mm,  # Magnet height [m]
            H4=0,  # Slot top height [m]
        )
    ]

    # Set the two magnets of the holes: material, parallel magnetization, length of the lamination
    for magnet in (rotor.hole[0].magnet_0, rotor.hole[0].magnet_1):
        magnet.mat_type = magnet_prius
        magnet.type_magnetization = 1
        magnet.Lmag = rotor.L1
    return (rotor,)


@app.cell
def _(rotor):
    # Draw the schematic of the hole shape
    fig_hole, _ax = rotor.hole[0].plot_schematics(
        is_default=True, is_show_fig=False, lam=rotor
    )
    fig_hole
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Machine

    The laminations, the shaft and the frame (none here) make the machine. It saves in a `.json` file, loaded back with
    `load`; it is the machine of the library.
    """)
    return


@app.cell
def _(USER_DIR, rotor, stator):
    from pyleecan.machine import MachineIPMSM, Shaft

    # Define the shaft (its diameter for the bearings, its length) and the machine
    shaft = Shaft(Drsh=rotor.Rint * 2, Lshaft=1.2)
    machine = MachineIPMSM(
        name="Toyota Prius 2004", stator=stator, rotor=rotor, shaft=shaft, frame=None
    )

    # Save the machine in the folder of the user and draw it
    machine.save(f"{USER_DIR}/getting_started/Toyota_Prius_2004.json")
    fig_machine, _ax = machine.plot(is_show_fig=False)
    fig_machine
    return (machine,)


@app.cell
def test_machine_of_the_library(library_machine, machine, np):
    # Compare the machine of the script with the one of the library: slots, winding, airgap, masses of the rotor
    stator_slot = machine.stator.slot.comp_surface(lam=machine.stator)
    library_slot = library_machine.stator.slot.comp_surface(lam=library_machine.stator)
    assert np.isclose(stator_slot, library_slot, rtol=1e-12)
    assert np.array_equal(
        machine.stator.winding.get_connection_mat(lam=machine.stator),
        library_machine.stator.winding.get_connection_mat(lam=library_machine.stator),
    )
    assert np.isclose(
        machine.comp_Rgap_mec(), library_machine.comp_Rgap_mec(), rtol=1e-12
    )
    masses = machine.rotor.comp_masses()
    library_masses = library_machine.rotor.comp_masses()
    for name in ("Mlam", "Mmag"):
        assert np.isclose(masses[name], library_masses[name], rtol=1e-12)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Beyond the interface

    A script defines what the interface does not. A machine of four laminations (`MachineUD`): a stator outside, two
    rotors and a stator inside:
    """)
    return


@app.cell
def _(np):
    from pyleecan import machine as machine_classes
    from pyleecan.slot import SlotW10, SlotW22

    # Radii and widths of the laminations and airgaps [m]
    Rext = 0.17
    W1, A1, W2, A2, W3, A3, W4 = 0.03, 0.0025, 0.02, 0.01, 0.02, 0.0025, 0.06

    # Define the outer stator
    lam1 = machine_classes.LamSlotWind(
        Rext=Rext, Rint=Rext - W1, is_internal=False, is_stator=True
    )
    lam1.slot = SlotW22(
        Zs=12, W0=2 * np.pi / 12 * 0.75, W2=2 * np.pi / 12 * 0.75, H0=0, H2=W1 * 0.65
    )
    lam1.winding = machine_classes.Winding(qs=3, p=2, Nlayer=2)

    # Define the outer rotor
    lam2 = machine_classes.LamSlot(
        Rext=lam1.Rint - A1, Rint=lam1.Rint - A1 - W2, is_internal=True, is_stator=False
    )
    lam2.slot = SlotW10(Zs=22, W0=0.025, W1=0.025, W2=0.015, H0=0, H1=0, H2=W2 * 0.75)

    # Define the inner rotor
    lam3 = machine_classes.LamSlot(
        Rext=lam2.Rint - A2,
        Rint=lam2.Rint - A2 - W3,
        is_internal=False,
        is_stator=False,
    )
    lam3.slot = SlotW10(
        Zs=22, W0=0.0175, W1=0.0175, W2=0.0125, H0=0, H1=0, H2=W3 * 0.75
    )

    # Define the inner stator
    lam4 = machine_classes.LamSlotWind(
        Rext=lam3.Rint - A3, Rint=lam3.Rint - A3 - W4, is_internal=True, is_stator=True
    )
    lam4.slot = SlotW10(Zs=12, W0=0.025, W1=0.025, W2=0.001, H0=0, H1=0, H2=W4 * 0.75)
    lam4.winding = machine_classes.Winding(qs=3, p=2, Nlayer=2)

    # Define the machine of the four laminations
    machine_ud = machine_classes.MachineUD(
        name="4 laminations machine", lam_list=[lam1, lam2, lam3, lam4], shaft=None
    )
    fig_ud, _ax = machine_ud.plot(is_show_fig=False)
    fig_ud
    return (SlotW10,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Axial ventilation ducts (`VentilationCirc`, `VentilationPolar`, `VentilationTrap`), notches on the bore or the yoke
    of any lamination (a notch is a slot shape: every shape of the library), and a bore of another shape
    (`BoreFlower`, `BoreSinePole`...). On a copy of the machine:
    """)
    return


@app.cell
def _(SlotW10, machine, np):
    from pyleecan.machine import BoreFlower, NotchEvenDist
    from pyleecan.slot import SlotCirc, VentilationCirc, VentilationPolar

    # Copy the machine
    machine_more = machine.model_copy(deep=True)
    rotor_more = machine_more.rotor

    # Add two rows of axial ventilation ducts in the rotor
    rotor_more.axial_vent = [
        VentilationCirc(Zh=8, Alpha0=0, D0=0.01, H0=rotor_more.Rext * 0.8),
        VentilationPolar(
            Zh=8, Alpha0=np.pi / 8, W1=np.pi / 20, D0=0.005, H0=rotor_more.Rext * 0.9
        ),
    ]

    # Add 12 notches on the bore of the stator and one on the yoke of the rotor
    notch_stator = SlotW10(
        Zs=12, W0=0.0025, W1=0.005, W2=0.0025, H0=0.002, H1=0.003, H2=0.01
    )
    notch_rotor = SlotCirc(Zs=1, W0=0.005, H0=0.005, is_bore=False)
    machine_more.stator.notch = [NotchEvenDist(notch_shape=notch_stator, alpha=0)]
    rotor_more.notch = [NotchEvenDist(notch_shape=notch_rotor, alpha=np.pi / 16)]

    # Give the rotor a bore of flower shape
    rotor_more.bore = BoreFlower(N=8, Rarc=0.06, alpha=np.pi / 8)
    fig_more, _ax = machine_more.plot(is_show_fig=False)
    fig_more
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## References

    [1] Z. Yang, M. Krishnamurthy and I. P. Brown, "Electromagnetic and vibrational characteristic of IPM over full
    torque-speed range", *2013 International Electric Machines & Drives Conference*, Chicago, IL, 2013, pp. 295-302.

    [2] P. Bonneel, J. Le Besnerais, E. Devillers, C. Marinel and R. Pile, "Design Optimization of Innovative
    Electrical Machines Topologies Based on Pyleecan Opensource Object-Oriented Software", *24th International
    Conference on Electrical Machines (ICEM)*, 2020 (the machines of more than two laminations).
    """)
    return


if __name__ == "__main__":
    app.run()
