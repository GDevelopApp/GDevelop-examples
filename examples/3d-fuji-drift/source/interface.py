# Objects of the asset store: the "Racing UI" menus and dialogs. Run by events.py.

imported_variants = []


def add_store_object(folder, name, file, content=None, behaviors=(), variant_name='', removed=(), labels=None):
    """Add an object of the asset store, with its variant and its images (like when it's added from the editor).

    `variant_name`: another variant is made, without the `removed` objects and with other button `labels`.
    """
    asset = json.load(open(os.path.join(HERE, 'data', 'ui', file + '.asset.json')))
    data = asset['objectAssets'][0]
    text = json.dumps(data)
    for used in data['resources']:
        file_name = 'ui-' + used['file'].lower().replace(' ', '-').replace('_', '-').replace('racing-', '')
        text = text.replace(json.dumps(used['name']), json.dumps(resource(file_name, used['kind'])))
    data = json.loads(text)
    if variant_name:
        data['object']['variant'] = data['variants'][0]['variant']['name'] = variant_name
        variant = data['variants'][0]['variant']
        variant['instances'] = [instance for instance in variant['instances'] if instance['name'] not in removed]
        for child in variant['objects']:
            if child['name'] in (labels or {}):
                child['content']['LabelText'] = labels[child['name']]
    for variant in data['variants']:
        if variant['variant']['name'] not in [other['variant']['name'] for other in imported_variants]:
            variant['variant'].update(assetStoreAssetId=asset['id'], assetStoreOriginalName=variant['variant']['name'])
            imported_variants.append(variant)
    for extension in data['requiredExtensions']:
        if extension['extensionName'] not in extension_names:
            extension_names.append(extension['extensionName'])
    size = data['variants'][0]['variant']
    object_sizes[name] = (size['areaMaxX'] - size['areaMinX'], size['areaMaxY'] - size['areaMinY'])
    return add_object(folder, {**data['object'], 'name': name, 'assetStoreId': asset['id'], 'behaviors': list(behaviors),
                               'content': {**data['object']['content'], **(content or {})}})


def show_centered(name, layer='Dialogs', z_order=100):
    width, height = object_sizes[name]
    return show(name, 640 - width / 2, 360 - height / 2, layer, z_order=z_order)


def add_variants(extensions):
    for variant in imported_variants:
        extension_name, object_name = variant['objectType'].split('::')
        extension = next(e for e in extensions if e['name'] == extension_name)
        custom_object = next(o for o in extension['eventsBasedObjects'] if o['name'] == object_name)
        custom_object.setdefault('variants', []).append(variant['variant'])
