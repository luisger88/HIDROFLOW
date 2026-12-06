"""pdf_builder.py — Exportador PDF para HidroFlow V2.0D.

Convierte expediente.md → expediente.pdf usando Pandoc.
Soporta modo ligero (HTML intermedio) y modo premium (wkhtmltopdf/xelatex).

Uso:
  python pdf_builder.py --expediente EXPEDIENTE/expediente.md --salida EXPEDIENTE/expediente.pdf
"""

import argparse, subprocess, shutil, os, sys
from pathlib import Path


def buscar_engine():
    """Busca el mejor motor PDF disponible."""
    if shutil.which('wkhtmltopdf'):
        return 'wkhtmltopdf'
    if shutil.which('xelatex'):
        return 'xelatex'
    if shutil.which('pdflatex'):
        return 'pdflatex'
    # Fallback: generar HTML que el usuario puede imprimir
    return 'html'


def construir_pdf(expediente_md, salida_pdf, engine=None):
    """Convierte expediente.md a PDF."""
    md_path = Path(expediente_md).resolve()
    pdf_path = Path(salida_pdf).resolve()
    work_dir = md_path.parent

    if not md_path.exists():
        print(f'ERROR: No existe {md_path}')
        return False

    if engine is None:
        engine = buscar_engine()

    print(f'Expediente: {md_path}')
    print(f'Motor PDF: {engine}')

    # Copiar graficos al directorio de trabajo si es necesario
    graficos_src = work_dir / 'graficos'
    if not graficos_src.exists():
        # Intentar ruta relativa desde el expediente
        alt = md_path.parent.parent / 'hf_geo' / '..'
        print(f'ADVERTENCIA: No se encontraron graficos en {graficos_src}')

    if engine == 'html':
        # Modo ligero: generar HTML
        html_path = pdf_path.with_suffix('.html')
        cmd = [
            'pandoc', str(md_path),
            '-o', str(html_path),
            '--standalone', '--self-contained',
            '--metadata', 'title=Expediente Integral HidroFlow',
        ]
        result = subprocess.run(cmd, cwd=str(work_dir), capture_output=True, text=True)
        if result.returncode == 0:
            print(f'HTML generado: {html_path}')
            print(f'Abra en navegador y use Imprimir → Guardar como PDF')
            return True
        else:
            print(f'ERROR: {result.stderr[:500]}')
            return False

    elif engine == 'wkhtmltopdf':
        # Modo premium: wkhtmltopdf
        html_path = pdf_path.with_suffix('.html')
        subprocess.run([
            'pandoc', str(md_path), '-o', str(html_path),
            '--standalone', '--metadata', 'title=Expediente Integral HidroFlow',
        ], cwd=str(work_dir), capture_output=True)

        result = subprocess.run([
            'wkhtmltopdf',
            '--enable-local-file-access',
            '--page-size', 'A4',
            '--margin-top', '20mm', '--margin-bottom', '20mm',
            '--margin-left', '15mm', '--margin-right', '15mm',
            '--footer-center', 'Página [page] de [topage]',
            str(html_path), str(pdf_path),
        ], capture_output=True, text=True)

        if result.returncode == 0 and pdf_path.exists():
            print(f'PDF generado: {pdf_path} ({pdf_path.stat().st_size / 1024:.0f} KB)')
            html_path.unlink(missing_ok=True)
            return True
        else:
            print(f'ERROR wkhtmltopdf: {result.stderr[:300]}')
            return False

    elif engine in ('xelatex', 'pdflatex'):
        # Modo premium: LaTeX
        result = subprocess.run([
            'pandoc', str(md_path),
            '-o', str(pdf_path),
            f'--pdf-engine={engine}',
            '--toc', '--toc-depth=2',
            '--metadata', 'title=Expediente Integral HidroFlow',
            '-V', 'geometry:margin=2.5cm',
            '-V', 'fontsize=11pt',
        ], cwd=str(work_dir), capture_output=True, text=True)

        if result.returncode == 0:
            print(f'PDF generado: {pdf_path} ({pdf_path.stat().st_size / 1024:.0f} KB)')
            return True
        else:
            print(f'ERROR LaTeX: {result.stderr[:300]}')
            return False

    else:
        print(f'Motor desconocido: {engine}')
        return False


def main():
    parser = argparse.ArgumentParser(description='HidroFlow PDF Builder V2.0D')
    parser.add_argument('--expediente', required=True, help='Ruta al expediente.md')
    parser.add_argument('--salida', required=True, help='Ruta de salida del PDF')
    parser.add_argument('--engine', default=None, help='Motor PDF (wkhtmltopdf, xelatex, html)')
    args = parser.parse_args()

    ok = construir_pdf(args.expediente, args.salida, args.engine)
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
