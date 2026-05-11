AOW_AGE_TABLE: dict[int, tuple[int, int]] = {
    1956: (66, 4),
    1957: (66, 7),
    1958: (66, 10),
    1959: (67, 0),
    1960: (67, 0),
    1961: (67, 0),
    1962: (67, 0),
    1963: (67, 3),
    1964: (67, 3),
    1965: (67, 0),
    1966: (67, 0),
    1967: (67, 0),
    1968: (67, 3),
    1969: (67, 3),
    1970: (67, 6),
    1971: (67, 6),
    1972: (67, 6),
    1973: (67, 9),
    1974: (67, 9),
    1975: (68, 0),
    1976: (68, 0),
    1977: (68, 0),
    1978: (68, 3),
    1979: (68, 3),
    1980: (68, 6),
    1981: (68, 6),
    1982: (68, 6),
    1983: (68, 9),
    1984: (68, 9),
    1985: (69, 0),
    1986: (69, 0),
    1987: (69, 0),
    1988: (69, 3),
    1989: (69, 3),
    1990: (69, 6),
    1991: (69, 6),
    1992: (69, 9),
    1993: (69, 9),
    1994: (70, 0),
    1995: (70, 0),
    1996: (70, 0),
    1997: (70, 0),
    1998: (69, 9),
    1999: (69, 9),
}

TAX_BRACKETS_2026_PRE_AOW: list[tuple[float, float]] = [
    (38_883, 0.3575),
    (78_426, 0.3756),
    (float("inf"), 0.4950),
]

TAX_BRACKETS_2026_POST_AOW: list[tuple[float, float]] = [
    (38_883, 0.19),
    (78_426, 0.19),
    (float("inf"), 0.4950),
]

ZVW_RATE: float = 0.0532

BOX3_EXEMPTION_2026: float = 59_357.0
BOX3_RATE: float = 0.36
BOX3_FICTITIOUS_RETURN_CASH: float = 0.0128
BOX3_FICTITIOUS_RETURN_INVESTMENTS: float = 0.06

AOW_FRANCHISE_2026: float = 17_500.0
JAARRUIMTE_FACTOR: float = 0.30

KELE_LIJFRENTE_AFKOOP_2026: float = 5_513.0
REVISIERENTE_PENALTY: float = 0.20
TIJDELIJKE_CAP_2026: float = 27_192.0

BRUTO_INKOMEN_CAP: float = 137_000.0

EIGENWONINGFORFAIT_RATE_2026: float = 0.0035
HRA_CAP_RATE_2026: float = 0.3748

KINDERBIJSLAG_PER_CHILD: float = 250.0 * 4
