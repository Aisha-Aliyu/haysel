"""Repairs the liquid solver in Blender's Python package. Import it before any liquid is baked.

The package loads the solver before the solver knows which class inherits from which, so a LevelsetGrid
has none of the functions of a Grid and every bake stops with "no attribute 'setConst'". Here each class
gets the functions of its parents.
"""

import ctypes

import manta

PARENTS = {
    "GridBase": "PbClass",
    "Grid<Real>": "GridBase",
    "Grid<int>": "GridBase",
    "Grid<Vec3>": "GridBase",
    "LevelsetGrid": "Grid<Real>",
    "FlagGrid": "Grid<int>",
    "MACGrid": "Grid<Vec3>",
    "Solver": "PbClass",
    "Mesh": "PbClass",
    "Shape": "PbClass",
    "Box": "Shape",
    "Cylinder": "Shape",
    "Sphere": "Shape",
    "ParticleBase": "PbClass",
    "ParticleSystem<BasicParticleData>": "ParticleBase",
    "ParticleSystem<ParticleIndexData>": "ParticleBase",
    "BasicParticleSystem": "ParticleSystem<BasicParticleData>",
    "ParticleIndexSystem": "ParticleSystem<ParticleIndexData>",
    "ParticleDataBase": "PbClass",
    "ParticleDataImpl<Real>": "ParticleDataBase",
    "ParticleDataImpl<int>": "ParticleDataBase",
    "ParticleDataImpl<Vec3>": "ParticleDataBase",
    "MeshDataBase": "PbClass",
    "MeshDataImpl<Real>": "MeshDataBase",
    "MeshDataImpl<int>": "MeshDataBase",
    "MeshDataImpl<Vec3>": "MeshDataBase",
}

python = ctypes.pythonapi
for name in ("PyDescr_NewMethod", "PyDescr_NewGetSet"):
    getattr(python, name).argtypes = [ctypes.py_object, ctypes.c_void_p]
    getattr(python, name).restype = ctypes.py_object
python.PyType_GetDict.argtypes = [ctypes.py_object]
python.PyType_GetDict.restype = ctypes.py_object
python.PyType_Modified.argtypes = [ctypes.py_object]
python.PyType_Modified.restype = None

# Where CPython keeps the C definition inside a method or property object (64 bit).
DEFINITION = 40


def parents(name):
    while name in PARENTS:
        name = PARENTS[name]
        yield name


def repair():
    makers = {"method_descriptor": python.PyDescr_NewMethod, "getset_descriptor": python.PyDescr_NewGetSet}
    for name in PARENTS:
        cls = getattr(manta, name, None)
        if not isinstance(cls, type):
            continue
        own = python.PyType_GetDict(cls)
        for parent in filter(None, (getattr(manta, p, None) for p in parents(name))):
            for key, value in list(vars(parent).items()):
                make = makers.get(type(value).__name__)
                if make and key not in own and not key.startswith("__"):
                    own[key] = make(cls, ctypes.c_void_p.from_address(id(value) + DEFINITION).value)
        python.PyType_Modified(cls)


repair()
