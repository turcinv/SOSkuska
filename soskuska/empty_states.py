"""Mochi scenes and a compact layout for genuine empty study lists."""

from functools import lru_cache

import customtkinter as ctk
from PIL import Image, ImageDraw

from localization import tr
from theme import COLORS as C
from tutor_visuals import MOCHI_FUR, MOCHI_INK, draw_mochi_face


ART_SIZE = (132, 90)


@lru_cache(maxsize=8)
def empty_scene(scene, mode):
    """Cache only Pillow artwork. Each label owns its own Tk image."""
    scale = 2
    image = Image.new("RGBA", (528, 360))
    draw = ImageDraw.Draw(image)
    halo, ground = C["raised"][mode], C["selected"][mode]
    accent, paper = C["accent"][mode], C["card"][mode]

    def coords(values):
        return tuple(v * scale for v in values)

    def line(points, color, width=3):
        draw.line([coords(point) for point in points], fill=color, width=width * scale, joint="curve")

    def ellipse(bounds, color):
        draw.ellipse(coords(bounds), fill=color)

    def box(bounds, radius, color, outline=None):
        draw.rounded_rectangle(coords(bounds), radius * scale, fill=color,
                               outline=outline, width=2 * scale)

    ellipse((12, 21, 252, 156), halo)
    ellipse((19, 132, 245, 160), ground)
    draw.arc(coords((16, 95, 98, 148)), 96, 238, fill="#B39DDC", width=12 * scale)
    ellipse((53, 78, 140, 148), MOCHI_FUR)
    ellipse((77, 102, 127, 141), "#EDE2FB")
    face = Image.new("RGBA", (192, 192))
    draw_mochi_face(ImageDraw.Draw(face), "waiting")
    face = face.crop((35, 40, 157, 152)).resize((218, 198), Image.Resampling.LANCZOS)
    image.alpha_composite(face, coords((38, 29)))

    if scene == "subjects":
        # Two pages with a lavender spine and a bookmark.
        box((135, 85, 185, 140), 7, paper, accent)
        box((185, 85, 235, 140), 7, paper, accent)
        line(((185, 90), (185, 139)), accent)
        for y in (104, 115, 126):
            line(((145, y), (174, y)), accent, 2)
            line(((195, y), (224, y)), accent, 2)
        draw.polygon([coords(p) for p in ((207, 86), (217, 86), (217, 108), (212, 103), (207, 108))],
                     fill="#E4A5C9")
    elif scene == "questions":
        box((141, 65, 217, 144), 10, paper, accent)
        box((161, 58, 197, 73), 5, "#B49BE5")
        for y in (88, 106, 124):
            ellipse((152, y, 158, y + 6), accent)
            line(((166, y + 3), (199, y + 3)), accent, 2)
        line(((205, 135), (231, 101)), "#E4A5C9", 8)
        line(((204, 136), (208, 130)), MOCHI_INK, 3)
    elif scene == "flashcards":
        box((145, 75, 228, 131), 9, "#B49BE5")
        box((138, 86, 221, 142), 9, paper, accent)
        ellipse((154, 101, 172, 119), "#DCCDF4")
        line(((158, 109), (162, 113), (168, 106)), MOCHI_INK, 2)
        for y in (104, 114, 125):
            line(((181, y), (207, y)), accent, 2)
    else:  # Knowledge Map
        line(((151, 110), (189, 79), (222, 90)), accent)
        line(((151, 110), (188, 135), (223, 125)), accent)
        for x, y, radius in ((151, 110, 11), (189, 79, 10), (222, 90, 8),
                             (188, 135, 10), (223, 125, 8)):
            ellipse((x - radius, y - radius, x + radius, y + radius), accent)
            ellipse((x - radius + 3, y - radius + 3, x + radius - 3, y + radius - 3), paper)

    ellipse((49, 126, 85, 146), "#CAB8EA")
    ellipse((111, 121, 145, 142), MOCHI_FUR)
    for x, y, color in ((167, 47, "#D5AAEF"), (228, 56, "#E4A5C9")):
        draw.polygon([coords(p) for p in ((x, y-8), (x+3, y-3), (x+8, y), (x+3, y+3),
                                         (x, y+8), (x-3, y+3), (x-8, y), (x-3, y-3))], fill=color)
    return image


class EmptyState(ctk.CTkFrame):
    """Keep the original notice readable with or without decorative art."""

    def __init__(self, app, parent, message="", *, scene=None):
        super().__init__(parent, fg_color=C["card"], corner_radius=16)
        self.app = app
        self.scene = None
        self.artwork = None
        self.layout_mode = None
        self.grid_columnconfigure(1, weight=1)
        self.message = app.label(self, "", 14, "secondary", wraplength=300, justify="left")
        self.bind("<Configure>", self.layout, add="+")
        self.set_message(message, scene=scene)

    def set_message(self, message, *, scene=None):
        """A missing scene is a text-only notice, such as a filter with no matches."""
        self.message.configure(text=tr(self.app, message))
        if scene is not None and scene != self.scene:
            if self.artwork is None:
                self.artwork = ctk.CTkLabel(self, text="", text_color=C["text"])
            self.artwork.configure(image=ctk.CTkImage(light_image=empty_scene(scene, 0),
                                                       dark_image=empty_scene(scene, 1),
                                                       size=ART_SIZE))
        self.scene = scene
        self.layout()

    def layout(self, event=None):
        native_width = event.width if event is not None else self.winfo_width()
        width = self.app.scroll.logical_pixels(native_width) if native_width > 1 else 430
        beside = self.scene is not None and width >= 365
        mode = (self.scene is not None, beside)
        if mode != self.layout_mode:
            self.layout_mode = mode
            if self.scene is not None:
                self.artwork.grid(row=0, column=0 if beside else 1, sticky="w",
                                  padx=(18, 12), pady=(8, 8) if beside else (8, 0))
            elif self.artwork is not None:
                self.artwork.grid_remove()
            self.message.grid(row=0 if beside or self.scene is None else 1, column=1, sticky="ew",
                              padx=(0 if beside else 18, 18), pady=14)
        wrap = max(120, int(width) - (ART_SIZE[0] + 52 if beside else 36))
        if self.message.cget("wraplength") != wrap:
            self.message.configure(wraplength=wrap)
