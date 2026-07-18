# ══════════════════════════════════════════════════════════════
#  Agente BI — arranque limpio de la app web
#  Mata cualquier proceso pegado al puerto y levanta Streamlit de cero.
#
#  Uso:   .\run.ps1              (puerto 8501 por defecto)
#         .\run.ps1 -Port 8502   (otro puerto)
# ══════════════════════════════════════════════════════════════

param(
    [int]$Port = 8501
)

# Corre siempre desde la carpeta del script (raíz del proyecto).
Set-Location -Path $PSScriptRoot

Write-Host ""
Write-Host "==  Agente BI  ==" -ForegroundColor Green

# 1) Liberar el puerto si quedó algo corriendo (evita procesos zombi).
$conns = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
if ($conns) {
    $conns | Select-Object -ExpandProperty OwningProcess -Unique | ForEach-Object {
        Write-Host "Cerrando proceso previo en el puerto $Port (PID $_)..." -ForegroundColor Yellow
        Stop-Process -Id $_ -Force -ErrorAction SilentlyContinue
    }
    Start-Sleep -Seconds 1
} else {
    Write-Host "Puerto $Port libre." -ForegroundColor DarkGray
}

# 2) Levantar Streamlit limpio (re-importa todos los módulos de cero).
Write-Host "Levantando la app en http://localhost:$Port ..." -ForegroundColor Green
Write-Host ""
python -m streamlit run app_web.py --server.port $Port
