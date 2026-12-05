import os
import logging

import pandas as pd
from unidecode import unidecode

import jellyfish

logger = logging.getLogger("__name__")
module_dir = os.path.dirname(__file__)

_departamentos_cache = None
_centros_poblados_cache = {}


def _load_departamentos():
    global _departamentos_cache
    if _departamentos_cache is None:
        file_path = os.path.join(module_dir, "../files/departamentos.csv")
        _departamentos_cache = pd.read_csv(file_path, converters={"code": str}).to_dict("records")
    return _departamentos_cache


def _load_centros_poblados(departamento_code):
    if departamento_code not in _centros_poblados_cache:
        file_path = os.path.join(module_dir, f"../files/centros_poblados/{departamento_code}.csv")
        _centros_poblados_cache[departamento_code] = pd.read_csv(
            file_path,
            converters={"codigo_departamento": str, "codigo_municipio": str, "codigo_centro_poblado": str},
        ).to_dict("records")
    return _centros_poblados_cache[departamento_code]


class _NameIndex:
    """The rows of one CSV with their names normalized once, for the closest-name lookups.

    ``names[i]`` is ``unidecode`` of row ``i``'s name, as the lookups compare it, and
    ``exact`` maps each of those names to the first row that has it.
    """

    def __init__(self, rows: list[dict], name_field: str):
        self.rows = rows
        self.names = [unidecode(row[name_field]) for row in rows]
        self.exact = {}
        for name, row in zip(self.names, rows):
            # The first row with a name wins, as it does in the scan in closest()
            self.exact.setdefault(name, row)

    def closest(self, received: str) -> dict:
        """The row whose name is closest to ``received``; the first in file order on a tie.

        An exact name is a dictionary lookup. Anything else scans every row by
        Levenshtein distance. An index without rows returns ``{}``.
        """
        if received in self.exact:
            return self.exact[received]
        if not self.rows:
            return {}
        # min() keeps the first of several equal distances
        closest_index = min(
            range(len(self.rows)),
            key=lambda index: jellyfish.levenshtein_distance(received, self.names[index]),
        )
        return self.rows[closest_index]


_departamentos_index = None
_centros_poblados_index = {}


def _departamentos_name_index() -> _NameIndex:
    global _departamentos_index
    if _departamentos_index is None:
        _departamentos_index = _NameIndex(_load_departamentos(), "name")
    return _departamentos_index


def _centros_poblados_name_index(departamento_code: str) -> _NameIndex:
    if departamento_code not in _centros_poblados_index:
        _centros_poblados_index[departamento_code] = _NameIndex(
            _load_centros_poblados(departamento_code), "nombre_centro_poblado"
        )
    return _centros_poblados_index[departamento_code]


def get_departament(received_departamento: str) -> dict:
    received_departamento = unidecode(received_departamento.upper())
    return _departamentos_name_index().closest(received_departamento)


def get_center_of_population(received_centro_poblado: str, departamento_code: str) -> dict:
    received_centro_poblado = unidecode(received_centro_poblado.upper())
    return _centros_poblados_name_index(departamento_code).closest(received_centro_poblado)


def separate_coordinadora_department_code_and_city(location: str) -> tuple[str, str]:
    city, department_code = location.split("(")
    if department_code:
        department_code = department_code.replace(")", "")
    return city.lower(), department_code


def get_department_by_coordinadora_location(department_code: str) -> str | None:
    departments = {
        "ANT": "Antioquia",
        "N/STDER": "Norte de Santander",
        "META": "Meta",
        "STDER": "Santander",
        "HLA": "Huila",
        "BOL": "Bolivar",
        "C/MARCA": "Cundinamarca",
        "CES": "Cesar",
        "C/NARE": "Casanare",
        "CDAS": "Caldas",
        "CAQ": "Caqueta",
        "GUAJ": "La Guajira",
        "VALLE": "Valle",
        "NAR": "Nariño",
        "MG/LENA": "Magdalena",
        "CAU": "Cauca",
        "BOY": "Boyaca",
        "TOL": "Tolima",
        "CHOCO": "Choco",
        "RS": "Risaralda",
        "ARAU": "Arauca",
        "QDIO": "Quindio",
        "ATL": "Atlantico",
        "CORD": "Cordoba",
        "P/MAYO": "Putumayo",
        "SUCRE": "Sucre",
        "VICH": "Vichada",
        "GUAI": "Guainia",
        "AMAZ": "Amazonas",
        "V/PES": "Vaupes",
        "S/ANDRES": "SAN ANDRÉS, PROVIDENCIA Y SANTA CATALINA",
        "G/VIARE": "Guaviare",
    }

    if department_code in departments:
        return departments[department_code].lower()
    else:
        return None
