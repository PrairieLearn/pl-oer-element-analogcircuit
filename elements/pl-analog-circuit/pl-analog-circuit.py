from dataclasses import dataclass
from typing import Literal, cast
import chevron
import lxml.html
import json
import prairielearn as pl  
import base64
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
ANALOG_CIRCUIT_TEMPLATE_NAME = "pl-analog-circuit.mustache"



def circuit_image(latex_string: str) -> str:
    document = "\n".join([
        r"\documentclass[dvisvgm]{article}",
        r"\usepackage{circuitikz}",
        r"\pagestyle{empty}",
        r"\begin{document}",
        latex_string,
        r"\end{document}",
    ])

    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / "circuit.tex").write_text(document, encoding="utf-8")

        result = subprocess.run(
            ["latex", "-no-shell-escape", "-interaction=nonstopmode",
            "-halt-on-error", "circuit.tex"],
            cwd=folder,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            errors="replace",
            timeout=30,
        )
        if result.returncode != 0:
            raise RuntimeError(f"LaTeX compilation failed:\n{result.stdout}")
        result2 =subprocess.run(
            ["dvisvgm","--verbosity=3", "--no-fonts", "--bbox=2pt",
             "--output=circuit.svg", "circuit.dvi"],
            cwd=folder, check=True, timeout=30,
        )
        if result2.returncode != 0:
            raise RuntimeError(f"LaTeX compilation failed:\n{result.stdout}")
        svg = (folder / "circuit.svg").read_bytes()

    encoded = base64.b64encode(svg).decode("ascii")
    return f"data:image/svg+xml;base64,{encoded}"
@dataclass
class defaults:
    debug = False
    width = 600
    height = 400
    format: Literal["json", "circuitikz"] = "json"
    scale = 1.0


def _get_name(element: lxml.html.HtmlElement) -> str:
    answers_name = pl.get_string_attrib(element, "answers-name", None)
    if answers_name is None:
        raise ValueError("pl-analog-circuit requires 'answers-name'")
    return answers_name


def prepare(element_html: str, data: pl.QuestionData) -> None:
    element: lxml.html.HtmlElement = lxml.html.fragment_fromstring(element_html)
    required_attribs = ["answers-name"]
    optional_attribs = [
        "debug",
        "width",
        "height",
        "format",
        "scale",
    ]

    pl.check_attribs(element, required_attribs, optional_attribs)

    name = _get_name(element)

    debug = pl.get_boolean_attrib(element, "debug", defaults.debug)
    width = pl.get_integer_attrib(element, "width", defaults.width)
    height = pl.get_integer_attrib(element, "height", defaults.height)
    format = pl.get_string_attrib(element, "format", defaults.format)
    scale = pl.get_float_attrib(element, "scale", defaults.scale)

    params = data["params"].setdefault(name, {})

    params["debug"] = debug
    params["width"] = width
    params["height"] = height
    params["scale"] = scale


def render(element_html: str, data: pl.QuestionData) -> str:
    element = lxml.html.fragment_fromstring(element_html)
    name = _get_name(element)
    if data["panel"] != "question":
        return ""

    with open(ANALOG_CIRCUIT_TEMPLATE_NAME, "r", encoding="utf-8") as f:
        template = f.read()

    params = data["params"][name]

    debug = params.get("debug", defaults.debug)
    width = params.get("width", defaults.width)
    height = params.get("height", defaults.height)
    scale = params.get("scale", defaults.scale)
    raw_circuit = element.text_content()

    html_params = {
        "question": True,
        "debug": debug,
        "width": width,
        "height": height,
        "img": circuit_image(raw_circuit)
    }
    return chevron.render(template, html_params)


def grade(element_html: str, data: pl.QuestionData) -> None:
    return None
