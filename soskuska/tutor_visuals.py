"""Local artwork and transcript styles for AI Study Studio."""
import re
from tkinter import font as tkfont

import customtkinter as ctk
from PIL import Image, ImageDraw
from theme import COLORS as C


HERO = C['selected']
HERO_BORDER = C['outline']
CHAT = '#24212D'
CHAT_TEXT = '#F2EDF8'
MOCHI_FUR = '#DCCDF4'
MOCHI_BLUSH = '#EBAFD0'
MOCHI_INK = '#3C2C53'

MOCHI_LABELS = {
    'waiting': 'Mochi is ready',
    'generating': 'Mochi is writing…',
    'success': 'Mochi finished the reply',
}


def draw_mochi_face(draw, state):
    """Draw Mochi's shared face in the original 192 px portrait coordinates."""
    fur, inner, ink = MOCHI_FUR, MOCHI_BLUSH, MOCHI_INK
    draw.polygon(((43, 99), (47, 42), (85, 67), (110, 67), (146, 42), (150, 99)), fill=fur)
    draw.polygon(((53, 78), (55, 55), (73, 70)), fill=inner)
    draw.polygon(((120, 71), (138, 55), (140, 78)), fill=inner)
    draw.ellipse((36, 65, 156, 151), fill=fur)
    draw.ellipse((49, 112, 67, 122), fill=inner)
    draw.ellipse((125, 112, 143, 122), fill=inner)
    for x in (74, 118):
        if state in ('success', 'resting', 'sleeping'):
            draw.arc((x - 9, 97, x + 9, 115), 190, 350, fill=ink, width=4)
        else:
            draw.ellipse((x - 4, 97, x + 4, 109), fill=ink)
    draw.polygon(((90, 112), (102, 112), (96, 118)), fill=ink)
    draw.arc((84, 111, 96, 124), 0, 155, fill=ink, width=3)
    draw.arc((96, 111, 108, 124), 25, 180, fill=ink, width=3)


def mochi_image(state, *, sparkle=0, size=72):
    """Draw a small, high-DPI cat portrait in the existing brand palette."""
    image = Image.new('RGBA', (192, 192))
    draw = ImageDraw.Draw(image)
    draw.ellipse((6, 6, 185, 185), fill='#3C3152', outline='#78649C', width=3)
    draw_mochi_face(draw, state)
    if state == 'generating':
        draw.rounded_rectangle((123, 123, 178, 159), radius=16, fill='#AF9BDD')
        for x in (136, 150, 164):
            draw.ellipse((x - 3, 138, x + 3, 144), fill=MOCHI_INK)
    elif state == 'success':
        draw.ellipse((127, 119, 175, 167), fill='#BAE8D4')
        draw.line(((139, 143), (148, 151), (162, 134)), fill='#234D43', width=5, joint='curve')
        if sparkle:
            for x, y, color in ((153, 32, '#F5D79D'), (171, 53, MOCHI_BLUSH), (29, 68, MOCHI_FUR)):
                draw.polygon(((x, y-sparkle), (x+3, y-3), (x+sparkle, y), (x+3, y+3),
                              (x, y+sparkle), (x-3, y+3), (x-sparkle, y), (x-3, y-3)), fill=color)
    elif state == 'studying':
        draw.polygon(((110, 125), (132, 117), (153, 125), (173, 117), (173, 151),
                      (153, 159), (132, 151), (110, 159)), fill='#C9B6F2', outline=MOCHI_INK, width=3)
        draw.line(((153, 126), (153, 155)), fill=MOCHI_INK, width=3)
    elif state == 'sleeping':
        moon = Image.new('L', image.size)
        crescent = ImageDraw.Draw(moon)
        crescent.ellipse((150, 54, 170, 74), fill=255)
        crescent.ellipse((157, 50, 175, 69), fill=0)
        image.paste('#F5D79D', (0, 0), moon)
    elif state != 'resting':
        draw.polygon(((151, 29), (156, 40), (167, 45), (156, 50),
                      (151, 61), (146, 50), (135, 45), (146, 40)), fill='#C9B6F2')
    return ctk.CTkImage(light_image=image, dark_image=image, size=(size, size))


FENCE = re.compile(r'^ {0,3}(`{3,}|~{3,})(.*)$')


def code_line_style(line, opening):
    """Return a display tag and the next fence state for one complete line."""
    match = FENCE.fullmatch(line.rstrip('\r'))
    if match:
        marker, info = match.groups()
        if opening is None and (marker[0] == '~' or '`' not in info):
            return 'code_fence', marker
        if (opening and marker[0] == opening[0] and len(marker) >= len(opening)
                and not info.strip(' \t')):
            return 'code_fence', None
    return ('code_text' if opening else None), opening


class TutorTranscript(ctk.CTkTextbox):
    """Tag assistant code in place so selection and the underlying text survive."""

    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        family = tkfont.nametofont('TkFixedFont', root=self).actual('family')
        self._code_font = (family, 14)
        style_transcript(self)
        self._scale_code_font()

    def _scale_code_font(self):
        # CTkTextbox forbids fonts on public tags. Set the native Text tags
        # here and rescale them beside CTk's regular transcript font.
        font = self._apply_font_scaling(self._code_font)
        for tag in ('code_fence', 'code_text'):
            self._textbox.tag_configure(tag, font=font)

    def _set_scaling(self, *args, **kwargs):
        super()._set_scaling(*args, **kwargs)
        if hasattr(self, '_code_font'):
            self._scale_code_font()

    def start_reply(self):
        self.mark_set('reply_line', 'end-1c')
        self.mark_gravity('reply_line', 'left')
        self._reply_offset = 0
        self._opening_fence = None
        self._provisional_code = False

    def style_reply(self, answer, *, final=False):
        """Style new lines and reclassify the tail when a split fence completes."""
        if self._provisional_code:
            self.tag_remove('code_text', 'reply_line', 'end-1c')
            self._provisional_code = False
        while self._reply_offset < len(answer):
            end = answer.find('\n', self._reply_offset)
            if end == -1:
                if not final:
                    if self._opening_fence:
                        self.tag_add('code_text', 'reply_line', 'end-1c')
                        self._provisional_code = True
                    return
                end = len(answer)
            tag, self._opening_fence = code_line_style(
                answer[self._reply_offset:end], self._opening_fence)
            boundary = 'reply_line + 1 lines' if end < len(answer) else 'end-1c'
            if tag:
                self.tag_add(tag, 'reply_line', boundary)
            self.mark_set('reply_line', boundary)
            self._reply_offset = min(end + 1, len(answer))


def style_transcript(widget):
    """Use native Text tags so streamed and saved replies stay selectable."""
    widget.tag_config('user_heading', foreground='#E4D4FE', background='#44365A',
                      lmargin1=16, lmargin2=16, rmargin=24, spacing1=12, spacing3=4)
    widget.tag_config('user_message', foreground=CHAT_TEXT, background='#382E49',
                      lmargin1=16, lmargin2=16, rmargin=24, spacing3=10)
    widget.tag_config('assistant_heading', foreground='#D2BCF8', background='#343044',
                      lmargin1=16, lmargin2=16, rmargin=24, spacing1=12, spacing3=4)
    widget.tag_config('assistant_message', foreground=CHAT_TEXT,
                      lmargin1=16, lmargin2=16, rmargin=24, spacing2=3)
    widget.tag_config('reply_status', foreground='#C5B9D2', lmargin1=16, lmargin2=16,
                      rmargin=24, spacing1=5, spacing3=10)
    widget.tag_config('code_text', foreground='#E8E2F8', background='#1B1924',
                      lmargin1=24, lmargin2=24, rmargin=24, spacing2=1, wrap='char')
    widget.tag_config('code_fence', foreground='#C8B6EA', background='#2F2741',
                      lmargin1=24, lmargin2=24, rmargin=24, spacing1=4, spacing3=4, wrap='char')
    widget.tag_raise('sel')
