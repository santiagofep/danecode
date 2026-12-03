# Dane code

```python

import danecode

#you can have typo errors in the arguments

department = "Santnder"
municipality = "Riongro"

municipality_data = danecode.get_data(department, municipality)

#Returns
municipality_data = {
    'department': 'Santander',
    'department_code': '68',
    'municipality': 'Rionegro',
    'municipality_code': '68615'
}

```

## Search a center of population

`search_center_of_population` returns every place whose name is close to the one
you give, with its Levenshtein distance, so you can tell an exact match from an
approximate one and spot names shared by several municipalities.

```python

import danecode

matches = danecode.search_center_of_population("Santa Elena", "Antioquia", max_distance=0)

#Returns
matches = [
    {
        'codigo_departamento': '05',
        'nombre_departamento': 'ANTIOQUIA',
        'codigo_municipio': '05001',
        'nombre_municipio': 'MEDELLÍN',
        'codigo_centro_poblado': '05001004',
        'nombre_centro_poblado': 'SANTA ELENA',
        'tipo': 'CP',
        'distancia': 0,
    }
]

```

- `department` accepts a name (`"Antioquia"`), a DANE code (`"05"`) or a Coordinadora
  abbreviation (`"ANT"`). Pass `None` to search every department.
- `max_distance` (default 2) is the largest distance accepted; `0` returns only exact matches.
- Results are sorted closest first. An empty list means nothing was close enough, and
  several results at distance 0 mean the name is ambiguous: `"Buenos Aires"` in Tolima
  exists in Ibagué and in Palocabildo.
