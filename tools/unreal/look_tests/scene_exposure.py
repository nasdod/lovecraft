"""Exposure for the look tests: how bright the picture is in each place. Used by lantern_test.py.

One value can't suit the whole cave. In a narrow passage the walls are close to
the lantern and burn out to white, so a place can have its own, darker value.
It works by itself while the camera moves:
  PPV_LookTest   the value for the whole level
  PPV_<place>    a box around one place, stronger than PPV_LookTest. Within
                 BLEND of the box the picture changes smoothly from one to the other.
Exposure is in stops: 1 lower = half as bright.
Tune by hand: select the volume > Exposure Compensation. Then copy the number
here, because lantern_test.py makes the volumes again on every run.
"""
import unreal

EXPOSURE = 1.0                                 # the whole level
PLACES = {                                     # place: (mesh the box is made around, exposure)
    "Passage": ("SM_BO_Passage_Rock", -0.5),
}
BLEND = 200.0                                  # cm around the box where the exposure changes
CAMERA_KELVIN = 4000.0                         # camera's white balance: 6500 = none, 2500 = flame looks white
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def add_volume(name, values):
    """A Post Process Volume that changes only the settings in `values`."""
    volume = actors.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0))
    volume.set_actor_label(name)
    settings = volume.get_editor_property("settings")
    for key, value in values.items():
        settings.set_editor_property(f"override_{key}", True)
        settings.set_editor_property(key, value)
    volume.set_editor_property("settings", settings)
    return volume


def add_level():
    """Fixed exposure and white balance everywhere, so the eye no longer "adapts"."""
    volume = add_volume("PPV_LookTest", {
        "auto_exposure_method": unreal.AutoExposureMethod.AEM_MANUAL,
        "auto_exposure_apply_physical_camera_exposure": False,
        "auto_exposure_bias": EXPOSURE,
        "white_temp": CAMERA_KELVIN,
    })
    volume.set_editor_property("unbound", True)
    return volume


def fit_box(volume, mesh_actor):
    """Move and stretch the volume over the mesh. False if the volume has no box to stretch."""
    centre, wanted = mesh_actor.get_actor_bounds(False)
    _, size = volume.get_actor_bounds(False)
    if min(size.x, size.y, size.z) < 1.0:
        return False
    volume.set_actor_scale3d(unreal.Vector(wanted.x / size.x, wanted.y / size.y, wanted.z / size.z))
    volume.set_actor_location(centre, False, False)
    return True


def add_place(name, mesh_label, exposure):
    mesh_actor = next((a for a in actors.get_all_level_actors() if a.get_actor_label() == mesh_label), None)
    if mesh_actor is None:
        unreal.log_warning(f"[scene_exposure] {mesh_label} is not in the level: no exposure for {name}")
        return None
    volume = add_volume(f"PPV_{name}", {"auto_exposure_bias": exposure})
    volume.set_editor_property("unbound", False)
    volume.set_editor_property("priority", 1.0)            # wins over PPV_LookTest, which has 0
    volume.set_editor_property("blend_radius", BLEND)
    if not fit_box(volume, mesh_actor):
        unreal.log_error(f"[scene_exposure] PPV_{name} has no box, so it does nothing")
        actors.destroy_actor(volume)
        return None
    unreal.log(f"[scene_exposure] {name}: exposure {exposure}")
    return volume


def add():
    """Make all the volumes and return them."""
    places = [add_place(name, *place) for name, place in PLACES.items()]
    return [add_level(), *(volume for volume in places if volume)]