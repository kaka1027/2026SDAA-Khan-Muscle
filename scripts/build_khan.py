"""Build the original Khan mascot with Blender 5.3 and export its web assets.

Run with blender --background --python scripts/build_khan.py
or with Python 3.13 and bpy 5.3 installed.
Pass --entrance-only (after Blender's -- separator) to rebuild just the run cycle.
"""

from math import cos, pi, radians, sin
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import bpy
from mathutils import Vector
import numpy as np


MEDIA = Path(__file__).resolve().parents[1] / "src" / "views" / "media"
ENTRANCE_ONLY = "--entrance-only" in sys.argv
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = 30


def material(name, color, roughness=0.72):
    surface = bpy.data.materials.new(name)
    surface.diffuse_color = (*color, 1)
    surface.use_nodes = True
    shader = surface.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = roughness
    return surface


skin = material("Warm bronze", (0.58, 0.28, 0.125))
skin_shadow = material("Skin shadow", (0.32, 0.105, 0.055))
hair = material("Midnight curls", (0.021, 0.019, 0.024))
hair_light = material("Curl highlights", (0.053, 0.040, 0.032))
jacket = material("Forest bomber", (0.043, 0.102, 0.078))
trim = material("Bomber trim", (0.025, 0.047, 0.04))
accent = material("Lime details", (0.62, 0.91, 0.13))
shirt = material("Off-white tee", (0.78, 0.75, 0.62))
pants = material("Charcoal trousers", (0.056, 0.064, 0.087))
shoe = material("Dark sneakers", (0.045, 0.056, 0.052))
lens = material("Smoky lenses", (0.017, 0.032, 0.032), 0.22)
glare = material("Lens reflection", (0.11, 0.23, 0.196), 0.35)


def finish(obj, name, surface, parent):
    obj.name = name
    obj.data.materials.append(surface)
    obj.parent = parent
    for face in obj.data.polygons:
        face.use_smooth = True
    return obj


def oval(name, center, scale, surface, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, location=center)
    obj = bpy.context.object
    obj.scale = scale
    return finish(obj, name, surface, parent)


def soft_box(name, center, size, radius, surface, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    obj = bpy.context.object
    obj.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bevel = obj.modifiers.new("Rounded edges", "BEVEL")
    bevel.width = radius
    bevel.segments = 3
    obj.modifiers.new("Face normals", "WEIGHTED_NORMAL")
    return finish(obj, name, surface, parent)


def pivot(name, center, parent=None):
    obj = bpy.data.objects.new(name, None)
    scene.collection.objects.link(obj)
    obj.parent = parent
    obj.location = center
    return obj


def capsule(name, start, end, radius, surface, parent=None):
    start, end = Vector(start), Vector(end)
    direction = end - start
    obj = oval(name, (start + end) / 2, (radius, radius, direction.length / 2 + radius), surface, parent)
    obj.rotation_euler = direction.to_track_quat("Z", "Y").to_euler()
    return obj


body = pivot("Khan", (0, 0, 0))
oval("Trousers waist", (0, 0.025, 1.02), (.31, .226, .22), pants, body)
standing_legs = []
for side in (-1, 1):
    x = side * .172
    standing_legs.append(capsule("Trouser leg", (x, .035, 1.02), (x * 1.20, .04, .37), .146, pants, body))
    sneaker = soft_box("Sneaker", (x * 1.27, -.072, .199), (.30, .48, .20), .095, shoe, body)
    sneaker.rotation_euler.z = side * .13
    sole = soft_box("Rubber sole", (x * 1.27, -.072, .125), (.31, .49, .080), .037, shirt, body)
    sole.rotation_euler.z = sneaker.rotation_euler.z
    standing_legs.extend((sneaker, sole))
    for z in (0, .059):
        standing_legs.append(soft_box("Laces", (x * 1.26, -.201 + z, .271 + z * .18), (.103, .024, .013), .005, shirt, body))

oval("Bomber body", (0, .028, 1.47), (.415, .249, .50), jacket, body)
oval("T-shirt", (0, -.175, 1.49), (.195, .097, .408), shirt, body)
oval("Jacket waistband", (0, -.007, 1.115), (.314, .224, .114), trim, body)
for side in (-1, 1):
    oval("Jacket front", (side * .237, -.163, 1.474), (.16, .102, .389), jacket, body)
    capsule("Jacket opening", (side * .12, -.235, 1.775), (side * .128, -.252, 1.227), .023, trim, body)
    capsule("Collar", (side * .08, -.062, 1.91), (side * .212, -.2, 1.759), .047, trim, body)
    capsule("Collar piping", (side * .104, -.094, 1.905), (side * .215, -.213, 1.784), .012, accent, body)
    capsule("Pocket seam", (side * .23, -.245, 1.35), (side * .314, -.194, 1.443), .012, trim, body)
oval("Khan badge", (-.263, -.264, 1.617), (.035, .015, .035), accent, body)
oval("Neck", (0, .002, 1.925), (.129, .121, .174), skin, body)

head = pivot("Head", (0, .01, 2.02), body)
oval("Face", (0, -.006, .302), (.327, .254, .365), skin, head)
oval("Jaw", (0, -.063, .158), (.244, .187, .204), skin, head)
oval("Nose", (0, -.26, .261), (.059, .075, .061), skin, head)
capsule("Smile", (-.056, -.247, .143), (0, -.252, .127), .009, skin_shadow, head)
capsule("Smile", (0, -.252, .127), (.052, -.247, .148), .009, skin_shadow, head)
oval("Hair cap", (0, .044, .49), (.336, .25, .239), hair, head)
for index in range(10):
    x = (index - 4.5) * .053
    lock = oval("Swept curls", (x, -.127 + .035 * (index % 3), .548 + index * .007),
                (.1, .139, .127 + .017 * (index % 2)), hair_light if index % 4 == 0 else hair, head)
    lock.rotation_euler.y = .35
for side in (-1, 1):
    oval("Ear", (side * .31, .002, .272), (.064, .073, .093), skin, head)
    oval("Sideburn", (side * .296, -.038, .385), (.035, .067, .088), hair, head)
    frame = soft_box("Sunglass frame", (side * .144, -.245, .342), (.266, .079, .154), .046, hair, head)
    frame.rotation_euler.z = side * .18
    glass = soft_box("Sunglass lens", (side * .144, -.284, .342), (.225, .030, .118), .026, lens, head)
    glass.rotation_euler.z = frame.rotation_euler.z
    capsule("Lens glint", (side * .144 - .047, -.303, .367),
            (side * .144 + .057, -.303, .378), .007, glare, head)
    capsule("Sunglass arm", (side * .267, -.225, .370), (side * .322, -.02, .336), .014, hair, head)
capsule("Sunglass bridge", (-.045, -.273, .361), (.045, -.273, .361), .018, hair, head)


def arm(side):
    upper = pivot("Right shoulder" if side == -1 else "Left shoulder",
                  (side * .331, .014, 1.733), body)
    capsule("Short sleeve", (0, 0, -.013), (0, 0, -.062), .119, jacket, upper)
    oval("Sleeve hem", (0, 0, -.143), (.115, .114, .033), trim, upper)
    capsule("Upper arm", (0, .009, -.179), (0, .002, -.357), .083, skin, upper)
    biceps = oval("Biceps", (0, -.062, -.247), (.117, .115, .143), skin, upper)
    lower = pivot("Elbow", (0, 0, -.38), upper)
    oval("Forearm", (0, -.008, -.117), (.081, .084, .208), skin, lower)
    oval("Wrist wrap", (0, -.004, -.273), (.064, .064, .057), trim, lower)
    oval("Wrist wrap stripe", (0, -.004, -.289), (.065, .065, .017), accent, lower)
    hand = pivot("Wrist", (0, -.005, -.333), lower)
    oval("Palm", (0, -.014, -.051), (.071, .042, .082), skin, hand)
    for offset, length in ((.043, .083), (.014, .09), (-.015, .078), (-.044, .062)):
        finger = side * offset
        capsule("Finger", (finger, -.013, -.088), (finger, -.014, -.088 - length), .015, skin, hand)
    capsule("Thumb", (side * .048, -.019, -.044), (side * .086, -.026, -.080), .022, skin, hand)
    return upper, lower, hand, biceps


right_upper, right_lower, right_hand, right_biceps = arm(-1)
left_upper, left_lower, left_hand, _ = arm(1)


def pose(frame, shoulder=15, elbow=-6, wrist=0, nod=0):
    rotations = (
        (right_upper, (-7, shoulder, -5)),
        (right_lower, (9, elbow, 0)),
        (right_hand, (0, wrist, 0)),
        (left_upper, (-4, -15, 0)),
        (left_lower, (11, 6, 0)),
        (head, (nod, 0, 0)),
    )
    for obj, angles in rotations:
        obj.rotation_euler = tuple(radians(angle) for angle in angles)
        obj.keyframe_insert(data_path="rotation_euler", frame=frame)
    flex = max(0, elbow) / 90
    right_biceps.scale = (.117 + .025 * flex, .115 + .032 * flex, .143 - .011 * flex)
    right_biceps.keyframe_insert(data_path="scale", frame=frame)


def bind_clip(name):
    for obj in scene.objects:
        if obj.animation_data and obj.animation_data.action:
            action = obj.animation_data.action
            slot = obj.animation_data.action_slot
            obj.animation_data.action = None
            track = obj.animation_data.nla_tracks.new()
            track.name = name
            strip = track.strips.new(name, 1, action)
            strip.action_slot = slot


if not ENTRANCE_ONLY:
    pose(1)
    pose(31, nod=-1.5)
    pose(61)
    bind_clip("Stand")
    pose(1)
    pose(14, 79, 87, -5, -3)
    pose(21, 80, 88, -23, -4)
    pose(28, 79, 86, 20, -3)
    pose(35, 80, 88, -23, -4)
    pose(42, 79, 86, 18, -2)
    pose(56)
    pose(62)
    bind_clip("Wave")

    scene.frame_set(1)
    bpy.ops.export_scene.gltf(filepath=str(MEDIA / "khan.glb"), export_format="GLB",
                             export_animation_mode="NLA_TRACKS", export_yup=True)


def aim(obj, point):
    obj.rotation_euler = (Vector(point) - obj.location).to_track_quat("-Z", "Y").to_euler()


bpy.ops.object.camera_add(location=(-.64, -7, 1.95))
camera = bpy.context.object
aim(camera, (0, 0, 1.4))
camera.data.type = "ORTHO"
camera.data.ortho_scale = 3.02
scene.camera = camera

for position, power, size, color in (
    ((-3.4, -4, 5), 470, 3, (1, .88, .76)),
    ((3.5, -3, 3.2), 275, 3.5, (.86, .95, 1)),
    ((1, 2.4, 4.6), 430, 2, (.78, 1, .64)),
):
    bpy.ops.object.light_add(type="AREA", location=position)
    light = bpy.context.object
    light.data.energy = power
    light.data.shape = "DISK"
    light.data.size = size
    light.data.color = color
    aim(light, (0, 0, 1.5))

scene.render.engine = "CYCLES"
scene.cycles.samples = 24
scene.cycles.use_denoising = True
scene.render.film_transparent = True
scene.render.resolution_x = 384
scene.render.resolution_y = 384
scene.render.image_settings.file_format = "WEBP"
scene.render.image_settings.color_mode = "RGBA"
scene.render.image_settings.quality = 88
scene.render.filepath = str(MEDIA / "khan-poster.webp")
if not ENTRANCE_ONLY:
    bpy.ops.render.render(write_still=True)


def render_entrance():
    """Render a transparent 4 × 4 sprite sheet of one original running cycle."""
    for obj in (right_upper, right_lower, right_hand, right_biceps, left_upper, left_lower, head):
        obj.animation_data_clear()
    for obj in standing_legs:
        obj.hide_render = True

    # Swap the open hands only in the entrance render, after exporting the wave.
    for side, hand in ((-1, right_hand), (1, left_hand)):
        for mesh in hand.children:
            mesh.hide_render = True
        # Roll around each forearm so the palm faces inward and the thumb stays on top.
        hand.rotation_euler = (radians(-8), 0, radians(-side * 90))
        oval("Closed palm", (0, -.009, -.064), (.067, .050, .077), skin, hand)
        for x, z in ((-.042, -.104), (-.015, -.114), (.013, -.113), (.040, -.101)):
            oval("Curled knuckle", (x, -.028, z), (.023, .039, .031), skin, hand)
        capsule("Tucked thumb", (side * .053, -.021, -.048),
                (side * .023, -.057, -.087), .025, skin, hand)

    legs = []
    for side in (-1, 1):
        hip = pivot("Running hip", (side * .172, .03, 1.02), body)
        knee = pivot("Running knee", (0, 0, -.37), hip)
        ankle = pivot("Running ankle", (0, 0, -.40), knee)
        capsule("Running thigh", (0, 0, -.04), (0, 0, -.32), .148, pants, hip)
        capsule("Running shin", (0, 0, -.03), (0, 0, -.34), .121, pants, knee)
        soft_box("Running sneaker", (0, -.11, -.045), (.29, .47, .20), .086, shoe, ankle)
        soft_box("Running sole", (0, -.11, -.129), (.30, .48, .068), .03, shirt, ankle)
        for z in (0, .058):
            soft_box("Running laces", (0, -.236 + z, .022 + z * .20), (.10, .024, .013), .005, shirt, ankle)
        legs.append((hip, knee, ankle))

    camera.location = (-2.45, -7, 2.02)
    aim(camera, (0, 0, 1.41))
    camera.data.ortho_scale = 3.18
    scene.cycles.samples = 8
    width, height = 512, 640
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.image_settings.file_format = "PNG"
    pixels = np.empty(width * height * 4, dtype=np.float32)
    atlas = np.zeros((4 * height, 4 * width, 4), dtype=np.float32)

    with TemporaryDirectory() as directory:
        scene.render.filepath = str(Path(directory) / "frame.png")
        for frame in range(16):
            phase = 2 * pi * frame / 16
            body.location.z = .06 + .07 * abs(sin(phase))
            body.rotation_euler = (radians(12), 0, radians(5) * sin(phase))
            head.rotation_euler = (radians(-8), 0, -radians(3) * sin(phase))
            for index, (hip, knee, ankle) in enumerate(legs):
                swing = sin(phase + index * pi)
                recovery = max(0, cos(phase + index * pi))
                hip.rotation_euler.x = radians(-17 - 43 * swing)
                knee.rotation_euler.x = radians(17 + 77 * recovery)
                ankle.rotation_euler.x = radians(-9 - 24 * recovery)
                upper, elbow = ((right_upper, right_lower), (left_upper, left_lower))[index]
                upper.rotation_euler = (radians(7 + 36 * swing), radians((-1, 1)[index] * -12), 0)
                elbow.rotation_euler = (radians(-78 - 13 * swing), 0, 0)
            right_biceps.scale = (.117, .115, .143)
            bpy.ops.render.render(write_still=True)
            image = bpy.data.images.load(scene.render.filepath, check_existing=False)
            image.pixels.foreach_get(pixels)
            row, column = 3 - frame // 4, frame % 4
            atlas[row * height:(row + 1) * height, column * width:(column + 1) * width] = pixels.reshape(height, width, 4)
            bpy.data.images.remove(image)

    sheet = bpy.data.images.new("Khan run cycle", 4 * width, 4 * height, alpha=True)
    sheet.pixels.foreach_set(atlas.ravel())
    sheet.filepath_raw = str(MEDIA / "khan-run-sheet.webp")
    sheet.file_format = "WEBP"
    sheet.save()


render_entrance()
