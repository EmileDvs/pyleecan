# Conventions

The signs, frames, directions and units of pyleecan. They matter when a result is compared with another code or a
publication: a rotor at another position, phases in another order or a force of the other sign give another curve
from the same machine.

## Units

SI units everywhere: lengths in m, angles in rad, currents in A, flux densities in T, forces in N, torques in N.m, losses
in W. The exceptions say so in their name or their description: the speed `N0` is in rpm, the `_deg` normalizations of
the axes are in degrees. The unit of each field ends its description in the API reference (`Slot isthmus width [m]`).

The currents and voltages of the dq frame are rms values (`OPdq.Id_ref`, `Iq_ref` in Arms, `Ud_ref`, `Uq_ref` in
Vrms). The phase currents given to `InputCurrent` (`Is`, `Ir`: one column per phase, one row per time step) are
instantaneous values in A.

## Geometry and angles

The machine lies in the plane (x, y), centered on the origin. Angles are counterclockwise from the x axis.

- A lamination with slots has a tooth centered on the x axis, so its slots are centered at `pi / Zs + k * 2 * pi / Zs`.
- On a rotor with magnets in slots (`LamSlotMag`), the first magnet is centered at `pi / (2 p)`, half a pole pitch.
  It is the first + pole and gives the d-axis of the rotor (`comp_angle_d_axis`), except for tangential
  magnetization (`type_magnetization=3`), whose d-axis is on the x axis. On a rotor with holes (`LamHole`) with magnets, the d-axis is also at
  `pi / (2 p)`.
- The airgap quantities (`OutMag.B`, the airgap surface force) are given on the angle axis of the stator frame, at
  the radius `Rag` (by default the middle of the mechanical airgap). Their components are `radial` (outward
  positive), `tangential` (counterclockwise positive) and `axial`.

## Rotation directions

Three directions, each +1 (counterclockwise) or -1 (clockwise), all -1 by default (`ROT_DIR_REF`,
`CURRENT_DIR_REF`, `PHASE_DIR_REF`):

| Field of the input | Direction of | Gives |
|---|---|---|
| `rot_dir` | the rotor | its angle `angle_rotor(t) = angle_rotor_initial + rot_dir * 2 * pi * N0 / 60 * t` |
| `current_dir` | the currents in time | the electrical angle `theta(t) = current_dir * 2 * pi * felec * t` (`felec = p * N0 / 60`) |
| `phase_dir` | the phases around the stator | the angle of phase `k`: `phi_k = phase_dir * 2 * pi * k / qs` |

From `Id` and `Iq` (rms), the current of phase `k` (peak) is

$$I_k(t) = \sqrt{2} \left( I_d \cos(\theta(t) + \varphi_k) - I_q \sin(\theta(t) + \varphi_k) \right)$$

When the phase currents are given (`InputCurrent.Is`), `phase_dir` is computed from them and replaces the one of the
input (a warning says so). Changing the order of the phases is then a change of the columns of `Is`, not of
`phase_dir`.

## dq frame

The Clarke transform keeps the amplitudes (factor `2 / qs`). The Park transform at the electrical angle `theta` is
`d = alpha cos(theta) + beta sin(theta)`, `q = -alpha sin(theta) + beta cos(theta)`, and `Id`, `Iq` are rms values (the
peak values divided by `sqrt(2)`; `n2dqh`, `dqh2n` of `pyleecan.scidatatool.utils.dqh_transformation`).

The d-axis of the stator is the angle where the magnetomotive force of the winding, for `Id = 1` Arms and `Iq = 0`, is
largest at `t = 0` (`LamSlotWind.comp_angle_d_axis`). The d-axis of the rotor is the one of its magnets (above); a rotor
with a winding has the d-axis of its winding, a rotor of steel only (holes without magnets) its d-axis on the x axis.

## Initial position of the rotor

`angle_rotor_initial` is the angle of the rotor at `t = 0`. Its default, 0, means "computed": the input replaces it
with `machine.comp_angle_rotor_initial()`, the angle that puts the d-axis of the rotor on the d-axis of the stator
(the difference of the two, for the synchronous machines; 0 for the others, as the induction machines).

```python
from pyleecan import load_machine

machine = load_machine("Toyota_Prius")
# Angle of the d-axis of the stator minus the one of the rotor [rad]
print(machine.comp_angle_rotor_initial())
```

To put the rotor at 0, give a whole period of the machine instead: `2 * pi`, or `2 * pi / per_a` with the spatial
periodicity of the machine (`machine.comp_periodicity_spatial()`). Code of pyleecan v1 giving `angle_rotor_initial=0`
meant a rotor at 0 (the default of v1 was None); in v2 the same code gets the computed angle.

## Torque, power and forces

- `OutMag.Tem` is the torque on the rotor, counterclockwise positive (FEMM: the torque of the blocks of the rotor about
  the origin).
- `OutMag.Pem_av` is `2 * pi * N0 / 60 * Tem_av`, with the speed `N0` (positive) and not the direction `rot_dir`.
- The airgap surface force (`ForceMT`, `OutForce.AGSF`) is the Maxwell stress on the stator, per unit area:
  `AGSF_r = -(Br^2 - Bt^2) / (2 mu_0)`, outward positive (the attraction of the stator toward the rotor is negative),
  and `AGSF_t = -Br Bt / mu_0`, counterclockwise positive.
- The nodal forces of `ForceTensor` are the divergence of the tensor (f = div T, as for the Maxwell tensor), at the
  nodes of its group; their sum over the group is zero.
- Losses are positive (W).

## Frames of the mesh solutions

The magnetic mesh solutions (`OutMag.meshsolution`) hold each quantity twice: in the stator frame (label `B_S`, on
the elements of the stator) and in the rotor frame (`B_R`, on the elements of the rotor), each on its own time axis.
`OutMag.get_meshsolution` merges them on one axis (label `B`). A model working on a group reads the frame of the group
(`_S` for the stator groups).
