import unittest
from catalog_translations.validation import validate


class MeasurementGuardTests(unittest.TestCase):
    def test_equivalent_dimension_weight_temperature_and_die_spacing(self):
        pairs = [
            ('5 square feet', '0,45 m²'), ('1 cubic foot', '0,027 m³'),
            ('10 cubic feet', '0,27 metros cúbicos'),
            ('10 cubic inches', '156,25 cm³'),
            ('6 inches', '15 cm'), ('six inches', '15 cm'),
            ('1 hit point/inch', '1 ponto de vida a cada 2,5 cm'),
            ('50 pounds per caster level', '25 kg por nível de conjurador'),
            ('Deals 1d6 fire damage (PH 238).', 'Causa 1d6 de dano de fogo (Livro do Jogador, página 254).'),
            ('Gaze attacks (DMG 294).', 'Ataques visuais (Livro do Mestre, página 291).'),
            ('See _DMG_ 95.', 'Veja Livro do Mestre, página 95.'),
            ("DUNGEON MASTER'S Guide, page 137", 'Livro do Mestre, página 137'),
            ('one-half mile and one-quarter mile', '800 m e 400 m'),
            ('Most coins are 50 to the pound.', 'A maioria das moedas pesa 0,5 kg a cada 50 unidades.'),
            ('Objects that weigh more than your caster level in pounds.', 'Objetos que pesem mais de 0,5 kg por nível de conjurador.'),
            ('twice your caster level in pounds', '1 kg por nível de conjurador'),
            ('half your caster level in pounds', '0,25 kg por nível de conjurador'),
            ('twice your caster level in pounds', 'o dobro de 0,5 kg por nível de conjurador'),
            ('1d8 + 4', '1d8+4'), ('about 40° F', 'cerca de 4 °C'), ('70 degrees Fahrenheit', '21 °C'),
        ]
        for en, pt in pairs:
            with self.subTest(en=en):
                validate({'description': en}, {'description': pt})

    def test_incorrect_values_still_blocked(self):
        pairs = [('5 square feet', '1,5 m²'), ('1 cubic foot', '0,3 m³'),
                 ('one-half mile', '400 m'), ('50 to the pound', '50 a cada 5 kg'),
                 ('your caster level in pounds', '1 kg por nível de conjurador'),
                 ('your caster level in pounds', '0,5 kg'),
                 ('twice your caster level in pounds', '0,5 kg por nível de conjurador'),
                 ('five times your caster level in pounds', '0,5 kg por nível de conjurador'),
                 ('half your caster level in pounds', '0,5 kg por nível de conjurador'),
                 ('your caster level in pounds', 'o dobro de 0,5 kg por nível de conjurador'),
                 ('half 50 pounds per caster level', '25 kg por nível de conjurador'),
                 ('twice 50 pounds per caster level', '25 kg por nível de conjurador'),
                 ('Deals 1d6 fire damage (PH 238).', 'Causa 1d8 de dano de fogo (Livro do Jogador, página 254).'),
                 ('See PH 238.', 'Veja Livro do Mestre, página 254.'),
                 ('See PH 238.', 'Veja o livro.'),
                 ('10 cubic inches', '25 cm³'),
                 ('1d8 + 4', '1d8+5'), ('40° F', '40 °C'), ('10 square feet', '0,9 m³')]
        for en, pt in pairs:
            with self.subTest(en=en), self.assertRaises(ValueError):
                validate({'description': en}, {'description': pt})


if __name__ == '__main__':
    unittest.main()
