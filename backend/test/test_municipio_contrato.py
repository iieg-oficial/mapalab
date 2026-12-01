from app.services.municipio_contrato import aplicar_contrato, resolver_meta


def _meta(campo=None, tipo=None):
    meta = {'hasMunicipio': True}
    if campo:
        meta['municipioField'] = campo
    if tipo:
        meta['municipioFieldType'] = tipo
    return meta


def test_campo_configurado_que_existe_se_respeta():
    meta = _meta('nombre', 'nombre')
    resolver_meta(meta, {'nombre', 'cvegeo_municipio'})
    assert meta['municipioField'] == 'nombre'
    assert meta['municipioFieldType'] == 'nombre'


def test_campo_configurado_que_no_existe_cae_al_contrato():
    meta = _meta('clave_municipio', 'clave')
    resolver_meta(meta, {'cvegeo_municipio'})
    assert meta['municipioField'] == 'cvegeo_municipio'
    assert meta['municipioFieldType'] == 'clave'


def test_campo_por_nombre_que_no_existe_cambia_a_clave():
    meta = _meta('municipio', 'nombre')
    resolver_meta(meta, {'cvegeo_municipio'})
    assert meta['municipioFieldType'] == 'clave'


def test_sin_campo_configurado_toma_el_contrato():
    meta = _meta()
    resolver_meta(meta, {'cvegeo_municipio'})
    assert meta['municipioField'] == 'cvegeo_municipio'


def test_sin_columnas_conocidas_no_toca_nada():
    meta = _meta('clave_municipio', 'clave')
    resolver_meta(meta, None)
    resolver_meta(meta, set())
    assert meta['municipioField'] == 'clave_municipio'


def test_sin_contrato_en_la_tabla_deja_la_configuracion():
    meta = _meta('clave_municipio', 'clave')
    resolver_meta(meta, {'otra'})
    assert meta['municipioField'] == 'clave_municipio'


def test_capa_sin_municipio_no_se_toca():
    meta = {'tags': ['x']}
    resolver_meta(meta, {'cvegeo_municipio'})
    assert 'municipioField' not in meta


def test_aplicar_recorre_hijos_por_su_propia_tabla():
    hijo = {'id': 'h', 'searchMeta': _meta('clave_municipio', 'clave'), 'children': []}
    hermano = {'id': 'k', 'searchMeta': _meta('clave_municipio', 'clave'), 'children': []}
    raiz = {'id': 'r', 'searchMeta': None, 'children': [hijo, hermano]}
    aplicar_contrato([raiz], {'h': {'cvegeo_municipio'}, 'k': {'clave_municipio', 'cvegeo_municipio'}})
    assert hijo['searchMeta']['municipioField'] == 'cvegeo_municipio'
    assert hermano['searchMeta']['municipioField'] == 'clave_municipio'
