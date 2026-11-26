## 1. Crear el entorno virtual de python
```powershell
cd src\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
# Si el anterior da UnauthorizedAccess hacer el siguiente comando
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned

pip install -r requirements.txt
```

## 2. Para que Vscode reconozca las librerias del entorno virtual
```
Ctrl+Shift+P
> Python: Select Interpreter
Elige el entorno virtual (si no aparece deberia estar en src\backend\.venv\Scripts\python.exe)
```

## 3. Encender el servidor y probar la pagina
```powershell
uvicorn app.main:app --reload
Abre http://127.0.0.1:8000/ en el navegador
```