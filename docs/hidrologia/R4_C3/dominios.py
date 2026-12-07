"""Lee definiciones de dominios codificados desde GDB_Items (solo lectura).
Uso: dominios.py <gdb> <prefijo_codigo>...  (imprime dominios con algún código que empiece por un prefijo)"""
import sys, re, warnings
import pyogrio
warnings.filterwarnings("ignore")
gdb = sys.argv[1]
pref = tuple(sys.argv[2:])
df = pyogrio.read_dataframe(gdb, layer="GDB_Items", read_geometry=False, LIST_ALL_TABLES="YES")
for _, r in df.iterrows():
    xml = r.get("Definition") or ""
    if "CodedValueDomain" not in xml:
        continue
    pares = re.findall(r"<Name>(.*?)</Name>\s*<Code[^>]*>(.*?)</Code>", xml, re.S)
    if not pref or any(c.strip().startswith(pref) for _, c in pares):
        nom = re.search(r"<DomainName>(.*?)</DomainName>", xml)
        print("==", nom.group(1) if nom else r.get("Name"))
        for n, c in pares:
            print("   ", c.strip(), "|", n.strip())
