"""Expressoes para reconhecer nomes de ambiente e areas escritas nas plantas."""
import re
AMB = re.compile(r"\b(SALA|ESTAR|JANTAR|COZ|SU[IÍ]TE|QUARTO|QTO|DORM|BANH|BWC|WC|LAVABO|LAVAND|[ÁA]REA DE SERV|[ÁA]\. ?SERV|A\.S|CIRC|HALL|VARANDA|SACADA|GARAG|ABRIGO|CLOSET|DESPENSA|DEP[ÓO]S|ESCRIT|GOURMET|CHURR|LAZER|PISCINA|DECK|TERRA[ÇC]O|HOME|COPA|ADEGA|BEDROOM|KITCHEN|LIVING|BATH|ESCADA)", re.I)
AREA = re.compile(r"(\d{1,4}[.,]\d{1,2})\s*m(?:²|2|\\U\+00B2)", re.I)
