"""Ojos, bocas y nariz comunes a todas las razas, letra a letra.

Una raza cambia los suyos con la misma clave en `Cabeza.rasgos`.
"""

RASGOS = {
    # El ojo cercano y el lejano, algo más estrecho.
    ("ojos", "abiertos"): ([".kkk.", "kddIk", "kdkIk", "kIkIk", "kIIdk", ".kkk."],
                           [".kk.", "kdIk", "kdIk", "kIkk", "kIdk", ".kk."]),
    ("ojos", "medio"): ([".....", ".....", ".kkk.", "kdkIk", "kIIIk", ".kkk."],
                        ["....", "....", ".kk.", "kdIk", "kIIk", ".kk."]),
    ("ojos", "cerrados"): ([".....", ".....", ".....", "L...L", ".LLL."],
                           ["....", "....", "....", "L..L", ".LL."]),
    ("ojos", "dormidos"): ([".....", ".....", ".....", "L...L", ".LLL."],
                           ["....", "....", "....", "L..L", ".LL."]),
    ("ojos", "felices"): ([".....", ".LLL.", "LLLLL", "L...L"], ["....", ".LL.", "LLLL", "L..L"]),
    ("ojos", "arriba"): ([".kkk.", "kIddk", "kIkdk", "kIIIk", "ddkdd", ".ddd."],
                         [".kk.", "kIdk", "kIIk", "kIIk", "dkkd", ".dd."]),
    ("ojos", "grandes"): ([".kkkk.", "kddddk", "kddddk", "kdkkdk", "kdIIdk", "kddddk", ".kkkk."],
                          [".kkk.", "kdddk", "kdddk", "kdkdk", "kdIdk", "kdddk", ".kkk."]),
    ("ojos", "aburridos"): ([".....", "PPPPP", "kkkkk", "kdIId", ".kkk."],
                            ["....", "PPPP", "kkkk", "kdId", ".kk."]),
    # En los juegos y al bostezar. Si la raza no pone otros, son sus felices y sus cerrados.
    ("ojos", "risa"): None,
    ("ojos", "bostezo"): None,
    ("ojos", "muertos"): ([".....", "L...L", "LL.LL", ".LLL.", "LL.LL", "L...L"],
                          ["....", "....", "L..L", ".LL.", ".LL.", "L..L"]),
    ("boca", "cerrada"): ["....M..", "M...M.M", ".MMM.M."],
    ("boca", "abierta"): ["....M..", "kkkkkk.", ".kppk..", "..kk..."],
    ("boca", "grande"): ["kkkkkk.", "kkkkkk.", "kppppk.", ".kppk.."],
    ("boca", "lengua"): ["kkkkkkk", ".kkkkk.", "..kppp.", "...ppp.", "...pp.."],
    ("boca", "recta"): [".......", "..MMMM."],
    ("boca", "torcida"): ["....MM.", ".MMM..."],
    "nariz": ["kkkk", "kdkk", ".kk."],
    "nariz_dormida": ["kkkk", "kdkk", ".kk."],
}
