from importlib.resources import files

import moderngl


class CinematicDisplay:
    """Render linear HDR, filter highlights at half resolution, then present SDR."""

    def __init__(self, context: moderngl.Context, vertex_shader: str, bloom: float, *, panorama: bool = False,
                 tone_curve: int = 0, scene_dtype: str = "f2"):
        self.context = context
        shaders = files("cosmic_engine").joinpath("shaders")
        self.blur = self.context.program(
            vertex_shader=vertex_shader,
            fragment_shader=shaders.joinpath("bloom.frag").read_text(encoding="utf-8"),
        )
        self.present = self.context.program(
            vertex_shader=vertex_shader,
            fragment_shader=shaders.joinpath("cinematic.frag").read_text(encoding="utf-8"),
        )
        self.blur_quad = self.context.vertex_array(self.blur, [])
        self.present_quad = self.context.vertex_array(self.present, [])
        self.present["scene_color"].value = 0
        self.present["bloom_color"].value = 1
        self.present["bloom_strength"].value = bloom
        self.present["tone_curve"].value = tone_curve
        self.blur["panorama"].value = panorama
        self.panorama = panorama
        self.scene_dtype = scene_dtype    # LIGHT-01/01: "f4" gives a float32 scene target (the reference path)
        self.size = None
        self.targets = ()

    def draw(self, triangle: moderngl.VertexArray, size: tuple[int, int]) -> None:
        destination = self.context.fbo
        if size != self.size:
            for target, texture in self.targets:
                target.release()
                texture.release()
            half_size = tuple(max(1, (dimension + 1) // 2) for dimension in size)
            textures = [self.context.texture(dimensions, 4, dtype=dtype)
                        for dimensions, dtype in ((size, self.scene_dtype), (half_size, "f2"), (half_size, "f2"))]
            for texture in textures:
                texture.filter = moderngl.LINEAR, moderngl.LINEAR
                texture.repeat_x = self.panorama
                texture.repeat_y = False
            self.targets = tuple((self.context.framebuffer(color_attachments=[texture]), texture) for texture in textures)
            self.size = size
            self.present["resolution"].value = size
            self.blur["target_size"].value = half_size

        scene = self.targets[0][0]
        scene.use()
        triangle.render(mode=moderngl.TRIANGLES, vertices=3)
        self.present_scene(destination)

    def present_scene(self, destination: moderngl.Framebuffer) -> None:
        """Apply both bloom passes and the display transform to the current HDR scene."""
        (_, scene_texture), (horizontal, horizontal_texture), (vertical, vertical_texture) = self.targets
        horizontal.use()
        scene_texture.use(location=0)
        self.blur["prefilter"].value = True
        self.blur["direction"].value = (1.0 / horizontal.width, 0.0)
        self.blur_quad.render(mode=moderngl.TRIANGLES, vertices=3)

        vertical.use()
        horizontal_texture.use(location=0)
        self.blur["prefilter"].value = False
        self.blur["direction"].value = (0.0, 1.0 / vertical.height)
        self.blur_quad.render(mode=moderngl.TRIANGLES, vertices=3)

        destination.use()
        scene_texture.use(location=0)
        vertical_texture.use(location=1)
        self.present_quad.render(mode=moderngl.TRIANGLES, vertices=3)
