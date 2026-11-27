from .base import Adapter


def get(lang: str) -> Adapter:
    if lang == "java":
        from .java import JavaAdapter

        return JavaAdapter()
    if lang == "python":
        from .python import PythonAdapter

        return PythonAdapter()
    raise ValueError(f"unsupported language: {lang}")
