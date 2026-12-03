"""Search centers of population by name, reporting how close each match is."""

from __future__ import annotations

import re
from typing import TypedDict

import jellyfish
from unidecode import unidecode

from .services import (
    _load_centros_poblados,
    _load_departamentos,
    get_department_by_coordinadora_location,
)


class CenterOfPopulationMatch(TypedDict):
    """A center of population found by `search_center_of_population`."""

    codigo_departamento: str
    nombre_departamento: str
    codigo_municipio: str
    nombre_municipio: str
    codigo_centro_poblado: str
    nombre_centro_poblado: str
    tipo: str
    distancia: int


def search_center_of_population(
    name: str, department: str | None = None, max_distance: int = 2
) -> list[CenterOfPopulationMatch]:
    """Find the centers of population whose name is within `max_distance` edits of `name`.

    Each center of population is compared by its own name and, when it is a municipal
    seat (`tipo` "CM"), also by its municipality's name. Comparisons ignore case,
    accents and punctuation. Unlike `coordinadora_center_of_population`, this returns
    every candidate with its distance, so the caller can tell an exact match from an
    approximate one, and an ambiguous name (several matches at the same distance in
    different municipalities) from a unique one.

    Args:
        name: Name of the place, without its department, e.g. "Santa Elena".
        department: Department to search in, as a name ("Antioquia"), a two-digit
            DANE code ("05") or a Coordinadora abbreviation ("ANT"). `None` searches
            every department.
        max_distance: Largest Levenshtein distance accepted. 0 returns only exact matches.

    Returns:
        The matching centers of population, closest first, then by name. Empty when
        no place is within `max_distance`.

    Raises:
        ValueError: If `name` is empty, `max_distance` is negative or `department`
            is not a known department.
    """
    if not isinstance(name, str) or not _normalize(name):
        raise ValueError(f"name must be a non-empty string, got {name!r}")
    if max_distance < 0:
        raise ValueError(f"max_distance must be 0 or greater, got {max_distance}")

    if department is None:
        department_codes = sorted({row["code"] for row in _load_departamentos()})
    else:
        department_codes = [_resolve_department_code(department)]

    normalized_name = _normalize(name)
    # A center of population can appear in several rows with the same code and other
    # names (e.g. San Antonio de Prado under Medellín's seat); each code is reported
    # once, under the row whose own name is closest.
    best_by_code: dict[str, tuple[tuple[int, int], CenterOfPopulationMatch]] = {}
    for department_code in department_codes:
        for centro_poblado in _load_centros_poblados(department_code):
            own_name_distance = jellyfish.levenshtein_distance(
                normalized_name, _normalize(centro_poblado["nombre_centro_poblado"])
            )
            distance = own_name_distance
            if centro_poblado["tipo"] == "CM":
                municipality_distance = jellyfish.levenshtein_distance(
                    normalized_name, _normalize(centro_poblado["nombre_municipio"])
                )
                distance = min(distance, municipality_distance)
            if distance > max_distance:
                continue
            rank = (distance, own_name_distance)
            place_code = centro_poblado["codigo_centro_poblado"]
            if place_code in best_by_code and best_by_code[place_code][0] <= rank:
                continue
            best_by_code[place_code] = (
                rank,
                CenterOfPopulationMatch(
                    codigo_departamento=centro_poblado["codigo_departamento"],
                    nombre_departamento=centro_poblado["nombre_departamento"],
                    codigo_municipio=centro_poblado["codigo_municipio"],
                    nombre_municipio=centro_poblado["nombre_municipio"],
                    codigo_centro_poblado=centro_poblado["codigo_centro_poblado"],
                    nombre_centro_poblado=centro_poblado["nombre_centro_poblado"],
                    tipo=centro_poblado["tipo"],
                    distancia=distance,
                ),
            )

    return sorted(
        (match for _, match in best_by_code.values()),
        key=lambda match: (
            match["distancia"],
            match["nombre_centro_poblado"],
            match["codigo_centro_poblado"],
        ),
    )


def _resolve_department_code(department: str) -> str:
    """Return the two-digit DANE code of a department given by name, code or Coordinadora abbreviation.

    Args:
        department: "Antioquia", "05" or "ANT". Names ignore case, accents and punctuation.

    Returns:
        The department's two-digit DANE code, e.g. "05".

    Raises:
        ValueError: If `department` does not name a known department.
    """
    if not isinstance(department, str) or not department.strip():
        raise ValueError(
            f"department must be a non-empty string or None, got {department!r}"
        )

    departamentos = _load_departamentos()
    known_codes = {row["code"] for row in departamentos}
    code_by_name = {_normalize(row["name"]): row["code"] for row in departamentos}

    stripped_department = department.strip()
    if stripped_department.isdigit() and stripped_department.zfill(2) in known_codes:
        return stripped_department.zfill(2)
    if _normalize(stripped_department) in code_by_name:
        return code_by_name[_normalize(stripped_department)]
    coordinadora_name = get_department_by_coordinadora_location(
        stripped_department.upper()
    )
    if coordinadora_name is not None and _normalize(coordinadora_name) in code_by_name:
        return code_by_name[_normalize(coordinadora_name)]
    raise ValueError(f"Unknown department: {department!r}")


def _normalize(text: str) -> str:
    """Return `text` in uppercase ASCII, with punctuation turned into single spaces.

    Returns:
        The normalized text, e.g. "BOGOTA D C" for "Bogotá, D.C.".
    """
    ascii_text = unidecode(text).upper()
    return re.sub(r"\s+", " ", re.sub(r"[^A-Z0-9]", " ", ascii_text)).strip()
