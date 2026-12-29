"""Cap the frame rate of the Unreal editor, so the laptop stays cool. For all stories.

Each story's Unreal project runs this file by itself when it opens:
  Project Settings > Plugins > Python > Startup Scripts
The finished games don't use it.
"""
import unreal

MAX_FPS = 30


def cap_frame_rate(_seconds):
    """Waits until the level is open, sets the cap once, then stops listening."""
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if world is None:
        return
    unreal.unregister_slate_post_tick_callback(waiting)
    unreal.SystemLibrary.execute_console_command(world, f"t.MaxFPS {MAX_FPS}")
    unreal.log(f"[limit_fps] frame rate capped at {MAX_FPS}")


waiting = unreal.register_slate_post_tick_callback(cap_frame_rate)