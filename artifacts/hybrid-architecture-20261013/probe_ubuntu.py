import importlib.util,json
print(json.dumps({name:importlib.util.find_spec(name) is not None for name in ("coverage","playwright","sklearn")}))
