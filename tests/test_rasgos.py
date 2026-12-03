from pyxis.rasgos import rasgos


def test_atribucion():
    assert rasgos("Feijóo: «No pactaremos a cualquier precio»")["atribucion"][:2] == ["comillas", "«Nombre:»"]
    assert "denuncia" in rasgos("El PSOE denuncia una campaña de bulos")["atribucion"]
    assert rasgos("El Congreso aprueba la ley de vivienda")["atribucion"] == []


def test_etiquetas_y_emotivo():
    r = rasgos("La ultraderecha arremete contra el sanchismo en un debate bochornoso")
    assert r["etiquetas"] == ["ultraderecha", "sanchismo/sanchista"]
    assert r["emotivo"] == ["bochornoso", "arremete"]
    assert rasgos("El Partido Comunista de China celebra su congreso")["etiquetas"] == []
    assert rasgos("Llegan 500 inmigrantes ilegales a Canarias")["etiquetas"] == ["«ilegal» en lugar de «irregular»"]
    assert rasgos("El progreso de la vacuna")["etiquetas"] == []


def test_enganche_pregunta_actores():
    r = rasgos("¿Qué pasará con el PSOE? Esto es lo que dice Sánchez")
    assert r["pregunta"] and "esto es lo que" in r["enganche"]
    assert [a["nombre"] for a in r["actores"]] == ["PSOE", "Pedro Sánchez"]
    r = rasgos("ÚLTIMA HORA: el PP gana")
    assert "MAYÚSCULAS" in r["enganche"] and r["atribucion"] == []
    assert "MAYÚSCULAS" not in rasgos("El PSOE y ERC pactan con el PNV")["enganche"]
    assert [a["nombre"] for a in rasgos("Abascal responde a Feijóo")["actores"]] == ["Santiago Abascal", "Alberto Núñez Feijóo"]


def test_voz_propia_y_cita():
    r = rasgos('Abascal: "Sánchez lidera un gobierno comunista"')
    assert r["etiquetas"] == [] and r["etiquetas_en_cita"] == ["comunista"]
    r = rasgos("Anatomía del 'progre cabreado'")
    assert r["etiquetas"] == [] and r["etiquetas_en_cita"] == ["progre"]
    assert rasgos("El sanchismo se atrinchera")["etiquetas"] == ["sanchismo/sanchista"]
    assert rasgos("El Ejército hace estallar un arsenal")["emotivo"] == []


def test_antetitulo_y_comillas_invertidas():
    r = rasgos("🔴 ÚLTIMA HORA | Muere el actor Michael Caine")
    assert r["enganche"] == []
    r = rasgos("Intxaurrondo desafía a la JEC: ”¿Es neutral entre el fascismo y la democracia?”")
    assert r["etiquetas"] == [] and r["etiquetas_en_cita"] == ["fascista"]


def test_evaluar():
    from pyxis.evaluar_rasgos import evaluar
    clave = [{"id": "a", "titulo": "x", "pred": {"etiquetas": ["okupa"]}}, {"id": "b", "titulo": "y", "pred": {"etiquetas": []}}]
    r = evaluar(clave, {"a": {"etiqueta": True}, "b": {"etiqueta": True}})["etiqueta"]
    assert (r["precision"], r["exhaustividad"], r["acuerdo"]) == (1.0, 0.5, 0.5)
