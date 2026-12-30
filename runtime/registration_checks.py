"""Cross-check the registrations exported by Latentverse, without evaluating a world."""


def _text(row, key, where, *, empty=False):
    value = row.get(key)
    if not isinstance(value, str) or (not empty and not value):
        expected = 'a string' if empty else 'a nonempty string'
        raise ValueError(f'{where}.{key} must be {expected}')
    return value


def _array(row, key, where):
    values = row.get(key)
    if not isinstance(values, list):
        raise ValueError(f'{where}.{key} must be an array')
    return values


def _names(row, key, where):
    names = _array(row, key, where)
    if not all(isinstance(name, str) and name for name in names):
        raise ValueError(f'{where}.{key} must contain nonempty strings')
    return names


def _rows(row, key, where, identity=None):
    seen = set()
    for index, item in enumerate(_array(row, key, where)):
        path = f'{where}.{key}[{index}]'
        if not isinstance(item, dict):
            raise ValueError(f'{path} must be an object')
        if identity:
            name = _text(item, identity, path)
            if name in seen:
                raise ValueError(f'{where}.{key} has duplicate {identity} {name}')
            seen.add(name)
        yield item


def _registrations(schema):
    if not isinstance(schema, dict) or schema.get('format') != 'latentverse.schema/1':
        raise ValueError('expected schema format latentverse.schema/1')
    _text(schema, 'module', 'schema')
    if type(schema.get('version')) is not int:
        raise ValueError('schema.version must be an integer')

    kinds = set()
    for kind in _names(schema, 'kinds', 'schema'):
        if kind in kinds:
            raise ValueError(f'duplicate kind {kind}')
        kinds.add(kind)

    def known(kind, where):
        if kind not in kinds:
            raise ValueError(f'{where} refers to unknown kind {kind}')

    root = schema.get('root')
    if not isinstance(root, dict):
        raise ValueError('schema.root must be an object')
    _text(root, 'id', 'root')
    known(_text(root, 'kind', 'root'), 'root')

    def targets(row, key='kinds'):
        name = row['name']
        values = _names(row, key, name)
        if not values:
            raise ValueError(f'{name}.{key} needs at least one kind')
        for kind in values:
            known(kind, name)
        return values

    # Properties are unique per kind. Observation names are unique across the registry.
    properties = {}
    for row in _rows(schema, 'properties', 'schema'):
        name = _text(row, 'name', 'property')
        unit = _text(row, 'unit', name, empty=True)
        for kind in targets(row):
            if (kind, name) in properties:
                raise ValueError(f'duplicate property {kind}.{name}')
            properties[kind, name] = unit
        if 'targets' in row:
            targets(row, 'targets')

    for row in _rows(schema, 'providers', 'schema', 'name'):
        name = row['name']
        prefix, _, suffix = name.partition('.')
        if not prefix or not suffix:
            raise ValueError(f'invalid provider name {name}')
        targets(row)
        for key in ('footprints', 'acceptsResolution'):
            if not isinstance(row.get(key), bool):
                raise ValueError(f'{name}.{key} must be a boolean')
        for key in ('unit', 'revision', 'method'):
            _text(row, key, name, empty=True)

    edges = set()
    for row in _rows(schema, 'edges', 'schema', 'parent'):
        parent = row['parent']
        known(parent, 'edge')
        for child in _rows(row, 'children', parent, 'child'):
            known(child['child'], parent)
            path = f"{parent} -> {child['child']}"
            if not isinstance(child.get('generated'), bool):
                raise ValueError(f'{path}.generated must be a boolean')
            if child['generated']:
                count = _text(child, 'count', path)
                _text(child, 'prefix', path)
                if (parent, count) not in properties:
                    raise ValueError(f'{path} needs count property {parent}.{count}')
            edges.add((parent, child['child']))

    forms = {}
    for offer in _rows(schema, 'capabilities', 'schema', 'provider'):
        provider = offer['provider']
        for form in _rows(offer, 'forms', provider, 'name'):
            name = form['name']
            forms[provider, name] = set(_names(form, 'fields', f'{provider}.{name}'))
        if not offer['forms']:
            raise ValueError(f'{provider} has no capability forms')

    return kinds, edges, properties, forms


def _requirements(schema):
    kinds, edges, properties, forms = _registrations(schema)
    for extension in _rows(schema, 'extensions', 'schema', 'name'):
        owner = extension['name']
        for need in _rows(extension, 'requires', owner):
            what = _text(need, 'type', owner)
            kind = _text(need, 'kind', owner)
            name = _text(need, 'name', owner, empty=what == 'kind')
            unit = _text(need, 'unit', owner, empty=True)
            fields = _names(need, 'fields', owner) if 'fields' in need else []
            if what == 'capability':
                # In capability requirements the kind column names the engine.
                offered = forms.get((kind, name))
                if offered is None:
                    yield f'{owner} needs capability {kind}.{name}'
                else:
                    for field in fields:
                        if field not in offered:
                            yield f'{owner} needs capability field {kind}.{name}.{field}'
            elif fields:
                yield f'{owner} requires fields on a non-capability {what}'
            elif what not in ('kind', 'edge', 'property'):
                yield f'{owner} has unknown requirement type {what}'
            elif kind not in kinds:
                yield f'{owner} needs kind {kind}'
            elif what == 'edge' and (kind, name) not in edges:
                yield f'{owner} needs edge {kind} -> {name}'
            elif what == 'property':
                actual = properties.get((kind, name))
                if actual is None:
                    yield f'{owner} requires missing property {kind}.{name} [{unit}]'
                elif actual != unit:
                    yield f'{owner} needs property {kind}.{name} in [{unit}], registered unit [{actual}]'


def issues(schema: object) -> list[str]:
    """Report unsatisfied requirements, stopping at the first malformed registration."""
    errors = []
    try:
        errors.extend(_requirements(schema))
    except ValueError as error:
        errors.append(str(error))
    # Several extensions repeat the same demand within a single registration.
    return list(dict.fromkeys(errors))
