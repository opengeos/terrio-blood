# terrio-blood Python Bindings

Python `ctypes` wrapper over the `terrio_wasm` C ABI shared library plus a CLI helper for `terrio-blood`.

## Build and Install

```sh
blood build terrio_wasm --emit cdylib -o libterrio_blood.so
pip install ./bindings/python
```

## Usage

```python
from terrio_blood import TerrioNative

t = TerrioNative("libterrio_blood.so")
x, y, z = t.transform_epsg(4326, 3857, -122.4194, 37.7749)
```
