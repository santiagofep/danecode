import unittest

from danecode import (
    coordinadora_center_of_population,
    get_data,
    search_center_of_population,
)


class TestGetData(unittest.TestCase):

    def test_exact_match(self):
        result = get_data("Santander", "Rionegro")
        self.assertEqual(result["department"], "Santander")
        self.assertEqual(result["department_code"], "68")
        self.assertEqual(result["municipality"], "Rionegro")
        self.assertEqual(result["municipality_code"], "68615")

    def test_fuzzy_match(self):
        result = get_data("Santnder", "Riongro")
        self.assertEqual(result["department"], "Santander")
        self.assertEqual(result["municipality"], "Rionegro")

    def test_bogota(self):
        result = get_data("Bogotá D.C.", "Bogotá D.C.")
        self.assertEqual(result["department_code"], "11")

    def test_empty_department_raises(self):
        with self.assertRaises(ValueError):
            get_data("", "Rionegro")

    def test_none_department_raises(self):
        with self.assertRaises(ValueError):
            get_data(None, "Rionegro")

    def test_empty_municipality_raises(self):
        with self.assertRaises(ValueError):
            get_data("Santander", "")


class TestCoordinadoraCenterOfPopulation(unittest.TestCase):

    def test_returns_expected_fields(self):
        place = coordinadora_center_of_population("MONTEZUMA (VALLE)")
        self.assertEqual(place["nombre_centro_poblado"], "MONTEZUMA")
        self.assertEqual(place["codigo_departamento"], "76")
        self.assertIn("codigo_municipio", place)
        self.assertIn("tipo", place)

    def test_empty_location_raises(self):
        with self.assertRaises(ValueError):
            coordinadora_center_of_population("")

    def test_invalid_format_raises(self):
        with self.assertRaises(ValueError):
            coordinadora_center_of_population("MONTEZUMA VALLE")

    def test_unknown_department_code_raises(self):
        with self.assertRaises(ValueError):
            coordinadora_center_of_population("MONTEZUMA (ZZZZZ)")


class TestSearchCenterOfPopulation(unittest.TestCase):

    def test_exact_match_returns_its_municipality(self):
        matches = search_center_of_population("Santa Elena", "Antioquia", max_distance=0)
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0]["nombre_municipio"], "MEDELLÍN")
        self.assertEqual(matches[0]["codigo_municipio"], "05001")
        self.assertEqual(matches[0]["tipo"], "CP")
        self.assertEqual(matches[0]["distancia"], 0)

    def test_ignores_case_accents_and_punctuation(self):
        matches = search_center_of_population("medellin", "Antioquia", max_distance=0)
        self.assertEqual(matches[0]["nombre_centro_poblado"], "MEDELLÍN")

    def test_ambiguous_name_returns_every_municipality(self):
        matches = search_center_of_population("Buenos Aires", "Tolima", max_distance=0)
        municipios = {match["nombre_municipio"] for match in matches}
        self.assertEqual(municipios, {"IBAGUÉ", "PALOCABILDO"})

    def test_approximate_match_reports_its_distance(self):
        matches = search_center_of_population("Don Matias", "Antioquia")
        self.assertEqual(matches[0]["nombre_centro_poblado"], "DONMATÍAS")
        self.assertEqual(matches[0]["distancia"], 1)

    def test_results_are_sorted_by_distance(self):
        matches = search_center_of_population("Don Matias", "Antioquia")
        distances = [match["distancia"] for match in matches]
        self.assertEqual(distances, sorted(distances))

    def test_max_distance_zero_excludes_approximate_matches(self):
        matches = search_center_of_population("Don Matias", "Antioquia", max_distance=0)
        self.assertEqual(matches, [])

    def test_no_match_returns_empty_list(self):
        self.assertEqual(search_center_of_population("Zzzzzz", "Valle"), [])

    def test_alias_rows_report_the_place_once(self):
        matches = search_center_of_population("Medellín", "Antioquia", max_distance=0)
        self.assertEqual([match["nombre_centro_poblado"] for match in matches], ["MEDELLÍN"])

    def test_alias_name_is_found(self):
        matches = search_center_of_population("San Antonio de Prado", "Antioquia", max_distance=0)
        self.assertEqual(matches[0]["nombre_municipio"], "MEDELLÍN")

    def test_department_by_code_and_coordinadora_abbreviation(self):
        by_name = search_center_of_population("Bello", "Antioquia", max_distance=0)
        self.assertEqual(search_center_of_population("Bello", "05", max_distance=0), by_name)
        self.assertEqual(search_center_of_population("Bello", "ANT", max_distance=0), by_name)

    def test_department_alias(self):
        matches = search_center_of_population("Alcala", "Valle", max_distance=0)
        self.assertEqual(matches[0]["codigo_departamento"], "76")

    def test_without_department_searches_every_department(self):
        matches = search_center_of_population("Santa Elena", max_distance=0)
        departamentos = {match["nombre_departamento"] for match in matches}
        self.assertIn("ANTIOQUIA", departamentos)
        self.assertIn("BOLÍVAR", departamentos)

    def test_empty_name_raises(self):
        with self.assertRaises(ValueError):
            search_center_of_population("", "Antioquia")

    def test_unknown_department_raises(self):
        with self.assertRaises(ValueError):
            search_center_of_population("Bello", "Narnia")

    def test_negative_max_distance_raises(self):
        with self.assertRaises(ValueError):
            search_center_of_population("Bello", "Antioquia", max_distance=-1)


if __name__ == "__main__":
    unittest.main()
