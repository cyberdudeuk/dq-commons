"""Write a TMDL createOrReplace script (relationships, then measures with descriptions and display folders)."""
def build(measures, rels=()):
    def q(n): return "'" + n.replace("'", "''") + "'"
    out = ["createOrReplace", ""]
    for name, frm, to, extra in rels:
        out += [f"\trelationship {name}"] + [f"\t\t{e}" for e in extra] + [f"\t\tfromColumn: {frm}", f"\t\ttoColumn: {to}", ""]
    for table, ms in measures.items():
        out.append(f"\tref table {table}")
        for name, expr, fmt, desc, folder in ms:
            out += [f"\t\t/// {desc}", f"\t\tmeasure {q(name)} = {expr}", f"\t\t\tformatString: {fmt}", f"\t\t\tdisplayFolder: {folder}", ""]
    return "\n".join(out) + "\n"
