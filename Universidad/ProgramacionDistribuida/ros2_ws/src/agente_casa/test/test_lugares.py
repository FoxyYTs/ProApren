from agente_casa.agente import a_caracter


def test_a_caracter():
    assert a_caracter('bano') == 'b'
    assert a_caracter(' Baño.\n') == 'b'
    assert a_caracter('dormitorio') == 'd'
    assert a_caracter('Sala') == 's'
    assert a_caracter('ninguno') is None
    assert a_caracter('cocina') is None
