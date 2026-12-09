#!/usr/bin/env python3
"""
Strict Monochrome / Minimal-Grayscale Academic Software Engineering SVG Library.
Implements OMG UML 2.5 and Yourdon-DeMarco DFD graphical standards for
undergraduate engineering theses and IEEE technical reports:
  - Pure white (#FFFFFF) background, crisp black (#000000) ink & strokes
  - Minimal neutral grayscale (#F4F4F4 / #E8E8E8) ONLY for structural headers/3D faces
  - ZERO gradients, ZERO shadows, ZERO website/dashboard cards, ZERO decorative color
"""

import html
import math
from pathlib import Path

FONT_SANS = "Arial, Helvetica, sans-serif"
FONT_MONO = "'Courier New', Consolas, monospace"


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


class AcademicSVG:
    def __init__(self, width: int, height: int, title: str = "", subtitle: str = ""):
        self.width = width
        self.height = height
        self.title = title
        self.subtitle = subtitle
        self.elements = []
        self.defs = []
        self._init_standard_defs()

    def _init_standard_defs(self):
        self.defs.append(
            """
  <marker id="arr-solid" viewBox="0 0 10 8" refX="9.2" refY="4" markerWidth="8.5" markerHeight="7" orient="auto-start-reverse">
    <path d="M 0 0 L 10 4 L 0 8 z" fill="#000000"/>
  </marker>
  <marker id="arr-open" viewBox="0 0 10 8" refX="9" refY="4" markerWidth="9" markerHeight="7.5" orient="auto-start-reverse">
    <path d="M 1 0.8 L 9.2 4 L 1 7.2" fill="none" stroke="#000000" stroke-width="1.4" stroke-linecap="square" stroke-linejoin="miter"/>
  </marker>
  <marker id="arr-inherit" viewBox="0 0 12 10" refX="11" refY="5" markerWidth="11" markerHeight="9.5" orient="auto-start-reverse">
    <path d="M 0.5 0.5 L 11 5 L 0.5 9.5 z" fill="#FFFFFF" stroke="#000000" stroke-width="1.3"/>
  </marker>
  <marker id="arr-comp" viewBox="0 0 16 10" refX="1" refY="5" markerWidth="13" markerHeight="8.5" orient="auto">
    <path d="M 1 5 L 8 1 L 15 5 L 8 9 z" fill="#000000" stroke="#000000" stroke-width="1"/>
  </marker>
  <marker id="arr-aggr" viewBox="0 0 16 10" refX="1" refY="5" markerWidth="13" markerHeight="8.5" orient="auto">
    <path d="M 1 5 L 8 1 L 15 5 L 8 9 z" fill="#FFFFFF" stroke="#000000" stroke-width="1.2"/>
  </marker>
  <pattern id="hatch-diag" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
    <line x1="0" y1="0" x2="0" y2="8" stroke="#666666" stroke-width="1.0"/>
  </pattern>
  <pattern id="hatch-light" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(-45)">
    <line x1="0" y1="0" x2="0" y2="7" stroke="#999999" stroke-width="0.9"/>
  </pattern>"""
        )

    def add(self, raw_svg: str):
        self.elements.append(raw_svg)

    def header_title(self, y: int = 24):
        if self.title:
            self.add(
                f'<text x="{self.width / 2:.1f}" y="{y}" text-anchor="middle" '
                f'font-family="{FONT_SANS}" font-size="15" font-weight="bold" fill="#000000">{esc(self.title)}</text>'
            )
        if self.subtitle:
            self.add(
                f'<text x="{self.width / 2:.1f}" y="{y + 16}" text-anchor="middle" '
                f'font-family="{FONT_SANS}" font-size="10.5" fill="#333333">{esc(self.subtitle)}</text>'
            )

    def text(self, x, y, txt, size=11.5, bold=False, italic=False, anchor="start", fill="#000000", mono=False):
        ff = FONT_MONO if mono else FONT_SANS
        fw = "bold" if bold else "normal"
        fs = "italic" if italic else "normal"
        self.add(
            f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" font-family="{ff}" '
            f'font-size="{size}" font-weight="{fw}" font-style="{fs}" fill="{fill}">{esc(txt)}</text>'
        )

    def multiline_text(self, cx, cy, lines, size=11.5, line_h=14.5, bold=False, italic=False, anchor="middle", fill="#000000", mono=False):
        total_h = (len(lines) - 1) * line_h
        start_y = cy - total_h / 2.0 + size * 0.35
        for idx, ln in enumerate(lines):
            self.text(cx, start_y + idx * line_h, ln, size=size, bold=bold, italic=italic, anchor=anchor, fill=fill, mono=mono)

    def rect(self, x, y, w, h, fill="#FFFFFF", stroke="#000000", sw=1.4, rx=0, dashed=False):
        da = ' stroke-dasharray="6,4"' if dashed else ""
        r_attr = f' rx="{rx}" ry="{rx}"' if rx else ""
        self.add(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{r_attr}{da}/>'
        )

    def line(self, x1, y1, x2, y2, stroke="#000000", sw=1.3, dashed=False, marker_end=None, marker_start=None):
        da = ' stroke-dasharray="5,4"' if dashed else ""
        me = f' marker-end="url(#{marker_end})"' if marker_end else ""
        ms = f' marker-start="url(#{marker_start})"' if marker_start else ""
        self.add(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{stroke}" stroke-width="{sw}"{da}{ms}{me}/>'
        )

    def polyline(self, pts, stroke="#000000", sw=1.3, dashed=False, marker_end=None, marker_start=None, fill="none"):
        pstr = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        da = ' stroke-dasharray="5,4"' if dashed else ""
        me = f' marker-end="url(#{marker_end})"' if marker_end else ""
        ms = f' marker-start="url(#{marker_start})"' if marker_start else ""
        self.add(
            f'<polyline points="{pstr}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" '
            f'stroke-linejoin="miter"{da}{ms}{me}/>'
        )

    def label_box(self, cx, cy, lines, size=10.5, line_h=13.0, italic=False, bold=False, pad_x=4, pad_y=2, border=False):
        if isinstance(lines, str):
            lines = [lines]
        max_len = max(len(l) for l in lines)
        est_w = max_len * size * 0.56 + pad_x * 2
        est_h = len(lines) * line_h + pad_y * 2
        stroke = "#000000" if border else "none"
        self.add(
            f'<rect x="{cx - est_w / 2:.1f}" y="{cy - est_h / 2:.1f}" width="{est_w:.1f}" height="{est_h:.1f}" '
            f'fill="#FFFFFF" stroke="{stroke}" stroke-width="0.9"/>'
        )
        self.multiline_text(cx, cy, lines, size=size, line_h=line_h, bold=bold, italic=italic, anchor="middle", fill="#000000")

    # =========================================================================
    # OMG UML 2.5 Standard Primitives
    # =========================================================================
    def uml_actor(self, cx, top_y, label_lines, scale=1.0):
        """Standard UML stick-figure actor."""
        if isinstance(label_lines, str):
            label_lines = [label_lines]
        r = 10 * scale
        head_cy = top_y + r
        neck_y = head_cy + r
        arm_y = neck_y + 8 * scale
        hip_y = neck_y + 26 * scale
        foot_y = hip_y + 18 * scale
        arm_span = 16 * scale
        leg_span = 13 * scale
        self.add(f'<circle cx="{cx:.1f}" cy="{head_cy:.1f}" r="{r:.1f}" fill="#FFFFFF" stroke="#000000" stroke-width="1.5"/>')
        self.line(cx, neck_y, cx, hip_y, sw=1.5)
        self.line(cx - arm_span, arm_y, cx + arm_span, arm_y, sw=1.5)
        self.line(cx, hip_y, cx - leg_span, foot_y, sw=1.5)
        self.line(cx, hip_y, cx + leg_span, foot_y, sw=1.5)
        for i, ln in enumerate(label_lines):
            self.text(cx, foot_y + 15 + i * 13.5, ln, size=11, bold=True, anchor="middle")

    def uml_usecase(self, cx, cy, rx, ry, lines):
        """Standard UML Use Case ellipse."""
        if isinstance(lines, str):
            lines = [lines]
        self.add(f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="#FFFFFF" stroke="#000000" stroke-width="1.4"/>')
        self.multiline_text(cx, cy, lines, size=11, line_h=13.5, anchor="middle")

    def uml_boundary(self, x, y, w, h, title):
        """Standard UML System Boundary rectangle."""
        self.rect(x, y, w, h, fill="#FFFFFF", stroke="#000000", sw=1.6)
        self.text(x + w / 2, y + 19, title, size=12.5, bold=True, anchor="middle")

    def uml_component_icon(self, x, y, scale=1.0):
        """Authentic OMG UML 2.5 top-right component icon (rectangle + 2 overlapping left tabs)."""
        w, h = 16 * scale, 20 * scale
        tw, th = 7 * scale, 4 * scale
        self.rect(x + tw * 0.5, y, w - tw * 0.5, h, fill="#FFFFFF", stroke="#000000", sw=1.1)
        self.rect(x, y + 4 * scale, tw, th, fill="#FFFFFF", stroke="#000000", sw=1.1)
        self.rect(x, y + 12 * scale, tw, th, fill="#FFFFFF", stroke="#000000", sw=1.1)

    def uml_component_box(self, x, y, w, h, name, details=None, stereotype="component", fill="#FFFFFF"):
        self.rect(x, y, w, h, fill=fill, stroke="#000000", sw=1.5)
        self.uml_component_icon(x + w - 22, y + 6, scale=0.85)
        self.text(x + w / 2 - 6, y + 16, f"«{stereotype}»", size=9.5, italic=False, anchor="middle", fill="#333333")
        self.text(x + w / 2 - 6, y + 31, name, size=11.5, bold=True, anchor="middle")
        if details:
            self.line(x, y + 38, x + w, y + 38, sw=0.9)
            for idx, ln in enumerate(details):
                self.text(x + 8, y + 52 + idx * 13.5, ln, size=9.8, anchor="start", fill="#111111")

    def uml_lollipop(self, x, y, stem_dx, stem_dy, label, label_dx=0, label_dy=-8, anchor="middle"):
        """Provided interface (ball/lollipop)."""
        bx, by = x + stem_dx, y + stem_dy
        self.line(x, y, bx, by, sw=1.3)
        self.add(f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="5.5" fill="#FFFFFF" stroke="#000000" stroke-width="1.4"/>')
        if label:
            self.text(bx + label_dx, by + label_dy, label, size=9.8, italic=True, anchor=anchor)

    def uml_socket(self, x, y, stem_dx, stem_dy, open_dir="right", label="", label_dx=0, label_dy=-8, anchor="middle"):
        """Required interface (semicircular socket)."""
        sx, sy = x + stem_dx, y + stem_dy
        self.line(x, y, sx, sy, sw=1.3)
        r = 7.5
        if open_dir == "right":
            d = f"M {sx + r:.1f} {sy - r:.1f} A {r} {r} 0 0 0 {sx + r:.1f} {sy + r:.1f}"
        elif open_dir == "left":
            d = f"M {sx - r:.1f} {sy - r:.1f} A {r} {r} 0 0 1 {sx - r:.1f} {sy + r:.1f}"
        elif open_dir == "down":
            d = f"M {sx - r:.1f} {sy + r:.1f} A {r} {r} 0 0 1 {sx + r:.1f} {sy + r:.1f}"
        else:
            d = f"M {sx - r:.1f} {sy - r:.1f} A {r} {r} 0 0 0 {sx + r:.1f} {sy - r:.1f}"
        self.add(f'<path d="{d}" fill="none" stroke="#000000" stroke-width="1.4"/>')
        if label:
            self.text(sx + label_dx, sy + label_dy, label, size=9.8, italic=True, anchor=anchor)

    def uml_node_3d(self, x, y, w, h, title, stereotype="device", depth=12, fill="#FFFFFF", dashed=False):
        """Standard OMG UML 2.5 3D cuboid deployment node."""
        da = ' stroke-dasharray="5,4"' if dashed else ""
        # Top face
        top_pts = f"{x:.1f},{y:.1f} {x+depth:.1f},{y-depth:.1f} {x+w+depth:.1f},{y-depth:.1f} {x+w:.1f},{y:.1f}"
        # Right face
        right_pts = f"{x+w:.1f},{y:.1f} {x+w+depth:.1f},{y-depth:.1f} {x+w+depth:.1f},{y+h-depth:.1f} {x+w:.1f},{y+h:.1f}"
        self.add(f'<polygon points="{top_pts}" fill="#EDEDED" stroke="#000000" stroke-width="1.4"{da}/>')
        self.add(f'<polygon points="{right_pts}" fill="#DCDCDC" stroke="#000000" stroke-width="1.4"{da}/>')
        self.rect(x, y, w, h, fill=fill, stroke="#000000", sw=1.5, dashed=dashed)
        if stereotype:
            self.text(x + w / 2, y + 16, f"«{stereotype}»", size=9.8, anchor="middle", fill="#333333")
            self.text(x + w / 2, y + 31, title, size=11.5, bold=True, anchor="middle")
            self.line(x, y + 38, x + w, y + 38, sw=0.9, dashed=dashed)
        else:
            self.text(x + w / 2, y + 19, title, size=11.5, bold=True, anchor="middle")
            self.line(x, y + 26, x + w, y + 26, sw=0.9, dashed=dashed)

    def uml_artifact(self, x, y, w, h, name, subtitle=None, stereotype="artifact"):
        """UML 2.5 Artifact box with top-right folded-corner document icon."""
        self.rect(x, y, w, h, fill="#FFFFFF", stroke="#000000", sw=1.2)
        # Document icon
        ix, iy = x + w - 16, y + 5
        self.add(f'<path d="M {ix} {iy} L {ix+8} {iy} L {ix+12} {iy+4} L {ix+12} {iy+14} L {ix} {iy+14} Z" fill="#FFFFFF" stroke="#000000" stroke-width="1.0"/>')
        self.add(f'<path d="M {ix+8} {iy} L {ix+8} {iy+4} L {ix+12} {iy+4}" fill="none" stroke="#000000" stroke-width="1.0"/>')
        self.text(x + 8, y + 14, f"«{stereotype}»", size=8.8, fill="#333333")
        self.text(x + 8, y + 27, name, size=10.3, bold=True)
        if subtitle:
            self.text(x + 8, y + 40, subtitle, size=9.0, fill="#333333")

    def uml_class_box(self, x, y, w, name, attrs, methods, stereotype=None, attr_line_h=13.5, meth_line_h=13.5):
        """Authentic 3-compartment UML 2.5 Class box. Returns exact rendered height."""
        hdr_h = 34 if stereotype else 24
        attr_h = max(18, len(attrs) * attr_line_h + 10)
        meth_h = max(18, len(methods) * meth_line_h + 10)
        total_h = hdr_h + attr_h + meth_h

        self.rect(x, y, w, hdr_h, fill="#F3F3F3", stroke="#000000", sw=1.4)
        self.rect(x, y + hdr_h, w, attr_h, fill="#FFFFFF", stroke="#000000", sw=1.4)
        self.rect(x, y + hdr_h + attr_h, w, meth_h, fill="#FFFFFF", stroke="#000000", sw=1.4)

        if stereotype:
            self.text(x + w / 2, y + 13, f"«{stereotype}»", size=9.2, anchor="middle", fill="#333333")
            self.text(x + w / 2, y + 27, name, size=11.5, bold=True, anchor="middle")
        else:
            self.text(x + w / 2, y + 16.5, name, size=11.5, bold=True, anchor="middle")

        for i, a in enumerate(attrs):
            self.text(x + 7, y + hdr_h + 14 + i * attr_line_h, a, size=9.6, mono=False)
        for i, m in enumerate(methods):
            self.text(x + 7, y + hdr_h + attr_h + 14 + i * meth_line_h, m, size=9.6, mono=False)
        return total_h

    def uml_state_box(self, x, y, w, h, name, entries):
        """UML 2.5 rounded state box with internal compartment."""
        self.rect(x, y, w, h, fill="#FFFFFF", stroke="#000000", sw=1.6, rx=10)
        self.line(x, y + 26, x + w, y + 26, sw=1.1)
        self.text(x + w / 2, y + 17.5, name, size=11.5, bold=True, anchor="middle")
        for i, ln in enumerate(entries):
            self.text(x + 10, y + 41 + i * 14, ln, size=9.8, anchor="start")

    def uml_fragment(self, x, y, w, h, op, guard=None):
        """UML 2.5 Combined Interaction Fragment (loop/alt/opt) with pentagon tab."""
        self.rect(x, y, w, h, fill="none", stroke="#000000", sw=1.3)
        tab_w = max(46, len(op) * 8 + 20)
        tab_h = 20
        pts = f"{x:.1f},{y:.1f} {x+tab_w:.1f},{y:.1f} {x+tab_w:.1f},{y+tab_h-6:.1f} {x+tab_w-7:.1f},{y+tab_h:.1f} {x:.1f},{y+tab_h:.1f}"
        self.add(f'<polygon points="{pts}" fill="#F2F2F2" stroke="#000000" stroke-width="1.3"/>')
        self.text(x + 8, y + 14, op, size=10.5, bold=True)
        if guard:
            self.text(x + tab_w + 8, y + 14, f"[{guard}]", size=10.2, italic=False)

    def uml_initial_node(self, cx, cy, r=7):
        self.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="#000000"/>')

    def uml_final_node(self, cx, cy, r_out=10, r_in=6):
        self.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r_out}" fill="#FFFFFF" stroke="#000000" stroke-width="1.6"/>')
        self.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r_in}" fill="#000000"/>')

    def uml_decision(self, cx, cy, half_w=16, half_h=14):
        pts = f"{cx:.1f},{cy-half_h:.1f} {cx+half_w:.1f},{cy:.1f} {cx:.1f},{cy+half_h:.1f} {cx-half_w:.1f},{cy:.1f}"
        self.add(f'<polygon points="{pts}" fill="#FFFFFF" stroke="#000000" stroke-width="1.5"/>')

    def uml_fork_bar(self, x, y, w, h=5):
        self.rect(x, y, w, h, fill="#000000", stroke="#000000", sw=1.0)

    def uml_action(self, x, y, w, h, lines):
        if isinstance(lines, str):
            lines = [lines]
        self.rect(x, y, w, h, fill="#FFFFFF", stroke="#000000", sw=1.4, rx=8)
        self.multiline_text(x + w / 2, y + h / 2, lines, size=10.5, line_h=13.5, anchor="middle")

    # =========================================================================
    # Yourdon & DeMarco DFD Standard Primitives
    # =========================================================================
    def dfd_entity(self, x, y, w, h, lines):
        """Yourdon-DeMarco External Entity (sharp rectangle)."""
        if isinstance(lines, str):
            lines = [lines]
        self.rect(x, y, w, h, fill="#F5F5F5", stroke="#000000", sw=1.7)
        self.multiline_text(x + w / 2, y + h / 2, lines, size=11.5, line_h=14.5, bold=True, anchor="middle")

    def dfd_process(self, cx, cy, r, pid, lines):
        """Yourdon-DeMarco Process (circle with horizontal ID divider)."""
        if isinstance(lines, str):
            lines = [lines]
        self.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="#FFFFFF" stroke="#000000" stroke-width="1.6"/>')
        div_y = cy - r * 0.44
        half_chord = math.sqrt(max(0.0, r * r - (div_y - cy) ** 2))
        self.line(cx - half_chord, div_y, cx + half_chord, div_y, sw=1.2)
        self.text(cx, cy - r * 0.62, pid, size=11.5, bold=True, anchor="middle")
        self.multiline_text(cx, cy + r * 0.14, lines, size=10.5, line_h=13.5, anchor="middle")

    def dfd_store(self, x, y, w, h, sid, lines):
        """Yourdon-DeMarco Data Store (parallel horizontal lines, left ID compartment, open right end)."""
        if isinstance(lines, str):
            lines = [lines]
        id_w = 34
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="#FFFFFF" stroke="none"/>')
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{id_w:.1f}" height="{h:.1f}" fill="#F2F2F2" stroke="none"/>')
        self.line(x, y, x + w, y, sw=1.6)
        self.line(x, y + h, x + w, y + h, sw=1.6)
        self.line(x, y, x, y + h, sw=1.6)
        self.line(x + id_w, y, x + id_w, y + h, sw=1.3)
        self.text(x + id_w / 2, y + h / 2 + 4, sid, size=11, bold=True, anchor="middle")
        self.multiline_text(x + id_w + (w - id_w) / 2, y + h / 2, lines, size=10.5, line_h=13.5, anchor="middle")

    # =========================================================================
    # Save SVG
    # =========================================================================
    def render(self) -> str:
        defs_xml = "\n".join(self.defs)
        body_xml = "\n  ".join(self.elements)
        return (
            f'<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.width} {self.height}" '
            f'width="{self.width}" height="{self.height}">\n'
            f'<defs>{defs_xml}\n</defs>\n'
            f'<rect x="0" y="0" width="{self.width}" height="{self.height}" fill="#FFFFFF"/>\n'
            f'  {body_xml}\n'
            f'</svg>\n'
        )

    def save(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.render(), encoding="utf-8")
