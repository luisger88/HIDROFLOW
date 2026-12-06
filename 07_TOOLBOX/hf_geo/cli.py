"""CLI principal de HF-GEO v1.0."""

import argparse
import json
import os
import sys

from hf_geo import __version__
from hf_geo.pipeline import ejecutar_pipeline_completo
from hf_geo.verificar import verificar_entradas, verificar_salida_cuenca


def main():
    parser = argparse.ArgumentParser(
        description=f'HF-GEO v{__version__} — Motor Geoespacial Portable',
    )
    sub = parser.add_subparsers(dest='comando', required=True)

    cmd_delimitar = sub.add_parser('delimitar', help='Delimitar cuenca y calcular parametros completos')
    cmd_delimitar.add_argument('--mdt', required=True, help='Ruta al GeoTIFF del MDT')
    cmd_delimitar.add_argument('--lon', required=True, type=float, help='Longitud del punto de salida')
    cmd_delimitar.add_argument('--lat', required=True, type=float, help='Latitud del punto de salida')
    cmd_delimitar.add_argument('--out', required=True, help='Directorio de salida')
    cmd_delimitar.add_argument('--umbral', type=int, default=500, help='Umbral de acumulacion para streams')
    cmd_delimitar.add_argument('--cobertura', default=None,
                               help='Ruta a la capa de coberturas (CAPA_COBERTURA, opcional). Genera coberturas.json')

    args = parser.parse_args()

    if args.comando == 'delimitar':
        errores_entrada = verificar_entradas(args.mdt, args.lon, args.lat)
        if errores_entrada:
            for e in errores_entrada:
                print(f'[ERROR] {e}')
            sys.exit(1)

        dir_temp = os.path.join(args.out, 'temp')
        print(f'HF-GEO v{__version__}')
        print(f'MDT: {args.mdt}')
        print(f'Punto: ({args.lon}, {args.lat})')
        print(f'Salida: {os.path.abspath(args.out)}')

        resultado = ejecutar_pipeline_completo(
            args.mdt, args.lon, args.lat, dir_temp, args.out,
            umbral_stream=args.umbral,
            capa_cobertura=args.cobertura,
        )

        for nombre, info in resultado['modulos'].items():
            if info.get('ok'):
                print(f'  [OK] {nombre} ({info.get("duracion_s", "?")}s)')
            else:
                print(f'  [FAIL] {nombre}: {info.get("error", "desconocido")}')

        if resultado['ok']:
            p = resultado.get('parametros', {})
            print(f'\n=== MODELO DE CUENCA ===')
            for k, v in p.items():
                print(f'  {k}: {v}')
            print(f'\nTotal: {resultado["duracion_total_s"]}s')
            print(f'Parametros guardados en: {os.path.join(args.out, "parametros.json")}')
        else:
            print(f'\n[FAIL] Pipeline fallo con {len(resultado.get("errores", []))} errores')
            for e in resultado.get('errores', []):
                print(f'  - {e}')
            sys.exit(1)


if __name__ == '__main__':
    main()
