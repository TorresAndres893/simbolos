#!/usr/bin/env python3
# simbolos.py
# Pipeline mínimo: lexer, parser, AST, tabla de símbolos, ETDS, generador 3D (decora AST)
# Salidas dentro de carpeta: out_<nombre_entrada>
# Requisitos: Python 3, matplotlib

import sys
from pathlib import Path
import matplotlib.pyplot as plt
import csv

# --------------------
# LÉXICO
# --------------------
class Token:
    def __init__(self,tipo,lexema):
        self.tipo=tipo
        self.lexema=lexema
    def __repr__(self):
        return f"Token({self.tipo},{self.lexema})"

def es_letra(c):
    return ('a'<=c<='z') or ('A'<=c<='Z') or c=='_'

def es_digito(c):
    return '0'<=c<='9'

def lex(texto):
    i=0
    n=len(texto)
    tokens=[]
    while i<n:
        c=texto[i]
        if c in ' \t\r\n':
            i+=1; continue
        if c=='/' and i+1<n and texto[i+1]=='/':
            i+=2
            while i<n and texto[i] != '\n': i+=1
            continue
        if es_letra(c):
            start=i
            while i<n and (es_letra(texto[i]) or es_digito(texto[i])): i+=1
            lexema=texto[start:i]
            if lexema in ('int','float','bool','if','else','while','print'):
                tokens.append(Token(lexema,lexema))
            else:
                tokens.append(Token('id',lexema))
            continue
        if es_digito(c):
            start=i
            while i<n and es_digito(texto[i]): i+=1
            if i<n and texto[i]=='.':
                i+=1
                if i<n and es_digito(texto[i]):
                    while i<n and es_digito(texto[i]): i+=1
                else:
                    raise Exception("Error lexico: punto sin decimales")
            lexema=texto[start:i]
            tokens.append(Token('num',lexema))
            continue
        # operadores y símbolos
        if c=='=':
            if i+1<n and texto[i+1]=='=':
                tokens.append(Token('EQ','==')); i+=2
            else:
                tokens.append(Token('ASIG','=')); i+=1
            continue
        if c=='!':
            if i+1<n and texto[i+1]=='=':
                tokens.append(Token('NE','!=')); i+=2
            else:
                raise Exception("Error lexico: '!' no soportado solo")
            continue
        if c=='<':
            if i+1<n and texto[i+1]=='=':
                tokens.append(Token('LE','<=')); i+=2
            else:
                tokens.append(Token('LT','<')); i+=1
            continue
        if c=='>':
            if i+1<n and texto[i+1]=='=':
                tokens.append(Token('GE','>=')); i+=2
            else:
                tokens.append(Token('GT','>')); i+=1
            continue
        if c==';': tokens.append(Token('PTOCOMA',';')); i+=1; continue
        if c==',': tokens.append(Token('COMA',',')); i+=1; continue
        if c=='{': tokens.append(Token('LLAVE_A','{')); i+=1; continue
        if c=='}': tokens.append(Token('LLAVE_C','}')); i+=1; continue
        if c=='(': tokens.append(Token('PAR_A','(')); i+=1; continue
        if c==')': tokens.append(Token('PAR_C',')')); i+=1; continue
        if c=='+': tokens.append(Token('MAS','+')); i+=1; continue
        if c=='-': tokens.append(Token('MENOS','-')); i+=1; continue
        if c=='*': tokens.append(Token('MULT','*')); i+=1; continue
        if c=='/': tokens.append(Token('DIV','/')); i+=1; continue
        raise Exception("Error lexico caracter invalido '"+c+"' en posicion "+str(i))
    tokens.append(Token('EOF','EOF'))
    return tokens

# --------------------
# NODOS AST
# --------------------
class Nodo: pass

class Programa(Nodo):
    def __init__(self,bloque): self.bloque=bloque

class Bloque(Nodo):
    def __init__(self,stmts): self.stmts=stmts

class Declaracion(Nodo):
    def __init__(self,tipo,ids):
        self.tipo=tipo; self.ids=ids

class Asignacion(Nodo):
    def __init__(self,ident,expr):
        self.ident=ident; self.expr=expr

class IfStmt(Nodo):
    def __init__(self,cond,thenp,elsep):
        self.cond=cond; self.thenp=thenp; self.elsep=elsep

class WhileStmt(Nodo):
    def __init__(self,cond,body):
        self.cond=cond; self.body=body

class PrintStmt(Nodo):
    def __init__(self,expr): self.expr=expr

class BinOp(Nodo):
    def __init__(self,op,left,right):
        self.op=op; self.left=left; self.right=right
        self.type=None; self.addr=None

class Num(Nodo):
    def __init__(self,valor):
        self.valor=valor
        self.type='int' if '.' not in valor else 'float'
        self.addr=None

class Id(Nodo):
    def __init__(self,nombre):
        self.nombre=nombre; self.type=None; self.addr=None

# --------------------
# PARSER (recursivo descendente)
# --------------------
class Parser:
    def __init__(self,tokens):
        self.tokens=tokens; self.pos=0; self.actual=self.tokens[0]

    def t(self):
        # helper que retorna tuple (tipo, lexema) de token actual
        return (self.actual.tipo, self.actual.lexema)

    def avanzar(self):
        self.pos += 1
        if self.pos < len(self.tokens):
            self.actual = self.tokens[self.pos]
        else:
            self.actual = Token('EOF','EOF')

    def consumir(self,tipo=None):
        if tipo and self.actual.tipo!=tipo:
            raise Exception("Error sintactico: se esperaba "+str(tipo)+" y vino "+str(self.actual.tipo))
        val=self.actual; self.avanzar()
        return val

    def parse(self):
        bloque=self.parse_BLOQUE()
        if self.actual.tipo!='EOF': raise Exception("Error: tokens sobrantes")
        return Programa(bloque)

    def parse_BLOQUE(self):
        stmts=self.parse_STMT_LIST(); return Bloque(stmts)

    def parse_STMT_LIST(self):
        stmts=[]
        while self.actual.tipo not in ('EOF','LLAVE_C'):
            if self.actual.tipo=='PTOCOMA':
                self.consumir('PTOCOMA'); continue
            stmts.append(self.parse_STMT())
        return stmts

    def parse_STMT(self):
        if self.actual.tipo in ('int','float','bool'):
            decl=self.parse_DECLARACION(); self.consumir('PTOCOMA'); return decl
        if self.actual.tipo=='id' and self.pos+1<len(self.tokens) and self.tokens[self.pos+1].tipo=='ASIG':
            asign=self.parse_ASIGNACION(); self.consumir('PTOCOMA'); return asign
        if self.actual.tipo=='if': return self.parse_IF()
        if self.actual.tipo=='while': return self.parse_WHILE()
        if self.actual.tipo=='print':
            pr=self.parse_PRINT(); self.consumir('PTOCOMA'); return pr
        if self.actual.tipo=='LLAVE_A':
            self.consumir('LLAVE_A'); bloque=self.parse_BLOQUE(); self.consumir('LLAVE_C'); return bloque
        raise Exception("Error sintactico inicio de sentencia: "+str(self.actual))

    def parse_DECLARACION(self):
        tipo=self.consumir().lexema
        ids=[self.consumir('id').lexema]
        while self.actual.tipo=='COMA':
            self.consumir('COMA'); ids.append(self.consumir('id').lexema)
        return Declaracion(tipo,ids)

    def parse_ASIGNACION(self):
        idt=self.consumir('id').lexema; self.consumir('ASIG'); expr=self.parse_EXPR_REL(); return Asignacion(idt,expr)

    def parse_IF(self):
        self.consumir('if'); self.consumir('PAR_A')
        cond=self.parse_EXPR_REL()
        self.consumir('PAR_C')
        thenp=self.parse_STMT(); elsep=None
        if self.actual.tipo=='else':
            self.consumir('else'); elsep=self.parse_STMT()
        return IfStmt(cond,thenp,elsep)

    def parse_WHILE(self):
        self.consumir('while'); self.consumir('PAR_A')
        cond=self.parse_EXPR_REL()
        self.consumir('PAR_C')
        body=self.parse_STMT(); return WhileStmt(cond,body)

    def parse_PRINT(self):
        self.consumir('print'); self.consumir('PAR_A'); expr=self.parse_EXPR(); self.consumir('PAR_C'); return PrintStmt(expr)

    # EXPR_REL -> EXPR (RELOP EXPR)?
    def parse_EXPR_REL(self):
        left = self.parse_EXPR()
        if self.actual.tipo in ('EQ','NE','LT','GT','LE','GE'):
            op = self.consumir().lexema
            right = self.parse_EXPR()
            return BinOp(op,left,right)
        return left

    # arithmetic expression
    def parse_EXPR(self):
        node=self.parse_TERM()
        while self.actual.tipo in ('MAS','MENOS'):
            op=self.consumir().lexema; right=self.parse_TERM(); node=BinOp(op,node,right)
        return node

    def parse_TERM(self):
        node=self.parse_FACTOR()
        while self.actual.tipo in ('MULT','DIV'):
            op=self.consumir().lexema; right=self.parse_FACTOR(); node=BinOp(op,node,right)
        return node

    def parse_FACTOR(self):
        if self.actual.tipo=='PAR_A':
            self.consumir('PAR_A'); nodo=self.parse_EXPR(); self.consumir('PAR_C'); return nodo
        if self.actual.tipo=='num':
            val=self.consumir('num').lexema; return Num(val)
        if self.actual.tipo=='id':
            nombre=self.consumir('id').lexema; return Id(nombre)
        raise Exception("Error sintactico factor: "+str(self.actual))

# --------------------
# TABLA DE SIMBOLOS
# --------------------
class TablaSimbolos:
    def __init__(self):
        self.pila=[{}]
    def entrar_ambito(self): self.pila.append({})
    def salir_ambito(self):
        if len(self.pila)>1: self.pila.pop()
        else: raise Exception("Error: salir_ambito en nivel 0")
    def insertar(self,nombre,tipo):
        if nombre in self.pila[-1]:
            raise Exception("Error semantico: redeclaracion de "+nombre)
        self.pila[-1][nombre]={'tipo':tipo,'inicializado':False}
    def asignar(self,nombre):
        for scope in reversed(self.pila):
            if nombre in scope:
                scope[nombre]['inicializado']=True
                return scope[nombre]
        raise Exception("Error semantico: variable no declarada "+nombre)
    def buscar(self,nombre):
        for scope in reversed(self.pila):
            if nombre in scope:
                return scope[nombre]
        return None
    def todas(self):
        res=[]; nivel=0
        for scope in self.pila:
            for k,v in scope.items():
                res.append((k,v['tipo'],v['inicializado'],nivel))
            nivel+=1
        return res

# --------------------
# GENERADOR 3D (decora AST)
# --------------------
class Generador3D:
    def __init__(self):
        self.temporal=0; self.etiqueta=0; self.codigo=[]
    def nuevo_temp(self):
        self.temporal+=1; return "t"+str(self.temporal)
    def nueva_etiqueta(self):
        self.etiqueta+=1; return "L"+str(self.etiqueta)
    def emit(self,instr):
        self.codigo.append(instr)

    def generar(self,nodo,ts):
        # devuelve la dirección (name o temp) que representa el valor del nodo
        if isinstance(nodo,Programa):
            return self.generar(nodo.bloque,ts)
        elif isinstance(nodo,Bloque):
            ts.entrar_ambito()
            for s in nodo.stmts:
                self.generar(s, ts)
            ts.salir_ambito()
            return None
        elif isinstance(nodo,Declaracion):
            for idn in nodo.ids:
                ts.insertar(idn,nodo.tipo)
            return None
        elif isinstance(nodo,Asignacion):
            info=ts.buscar(nodo.ident)
            if not info: raise Exception("Error semantico: "+nodo.ident+" no declarado")
            dir_expr=self.generar(nodo.expr,ts)
            self.emit(f"{nodo.ident} = {dir_expr}")
            ts.asignar(nodo.ident)
            return None
        elif isinstance(nodo,IfStmt):
            cond=self.generar(nodo.cond,ts)
            Lf=self.nueva_etiqueta(); Ls=self.nueva_etiqueta()
            self.emit(f"ifFalse {cond} goto {Lf}")
            self.generar(nodo.thenp,ts)
            self.emit(f"goto {Ls}")
            self.emit(f"{Lf}:")
            if nodo.elsep: self.generar(nodo.elsep,ts)
            self.emit(f"{Ls}:")
            return None
        elif isinstance(nodo,WhileStmt):
            Li=self.nueva_etiqueta(); Lf=self.nueva_etiqueta()
            self.emit(f"{Li}:")
            cond=self.generar(nodo.cond,ts)
            self.emit(f"ifFalse {cond} goto {Lf}")
            self.generar(nodo.body,ts)
            self.emit(f"goto {Li}")
            self.emit(f"{Lf}:")
            return None
        elif isinstance(nodo,PrintStmt):
            dirr=self.generar(nodo.expr,ts)
            self.emit(f"print {dirr}")
            return None
        elif isinstance(nodo,BinOp):
            l = self.generar(nodo.left,ts)
            r = self.generar(nodo.right,ts)
            t = self.nuevo_temp()
            # operation label: use original op string (==, !=, +, etc.)
            self.emit(f"{t} = {l} {nodo.op} {r}")
            nodo.addr = t
            # infer type conservatively
            left_type = getattr(nodo.left, 'type', None)
            right_type = getattr(nodo.right, 'type', None)
            if left_type=='float' or right_type=='float':
                nodo.type='float'
            else:
                # if any operand is None but one is numeric string with dot, check
                if isinstance(nodo.left, Num) and nodo.left.type=='float': nodo.type='float'
                elif isinstance(nodo.right, Num) and nodo.right.type=='float': nodo.type='float'
                else: nodo.type='int'
            return t
        elif isinstance(nodo,Num):
            t=self.nuevo_temp()
            self.emit(f"{t} = {nodo.valor}")
            nodo.addr = t
            nodo.type = 'float' if '.' in nodo.valor else 'int'
            return t
        elif isinstance(nodo,Id):
            info = ts.buscar(nodo.nombre)
            if not info: raise Exception("Error semantico: "+nodo.nombre+" no declarado")
            nodo.addr = nodo.nombre
            nodo.type = info['tipo']
            return nodo.nombre
        else:
            return None

# --------------------
# UTIL: convertir AST a estructura grafica y dibujar con matplotlib
# --------------------
class NodoAST:
    def __init__(self, texto):
        self.texto = texto; self.hijos = []
    def agregar_hijo(self, n): self.hijos.append(n)

def convertir_ast_a_formato_grafico(nodo):
    if isinstance(nodo, Programa):
        raiz = NodoAST("Programa"); raiz.agregar_hijo(convertir_ast_a_formato_grafico(nodo.bloque)); return raiz
    if isinstance(nodo, Bloque):
        n = NodoAST("Bloque")
        for s in nodo.stmts: n.agregar_hijo(convertir_ast_a_formato_grafico(s))
        return n
    if isinstance(nodo, Declaracion):
        n = NodoAST(f"Declaracion:{nodo.tipo}")
        for idn in nodo.ids: n.agregar_hijo(NodoAST(f"id:{idn}"))
        return n
    if isinstance(nodo, Asignacion):
        n = NodoAST(f"Asignacion:{nodo.ident}")
        n.agregar_hijo(convertir_ast_a_formato_grafico(nodo.expr))
        return n
    if isinstance(nodo, IfStmt):
        n = NodoAST("If")
        n.agregar_hijo(convertir_ast_a_formato_grafico(nodo.cond))
        n_then = convertir_ast_a_formato_grafico(nodo.thenp)
        n.agregar_hijo(n_then)
        if nodo.elsep: n_else = convertir_ast_a_formato_grafico(nodo.elsep); n.agregar_hijo(n_else)
        return n
    if isinstance(nodo, WhileStmt):
        n = NodoAST("While"); n.agregar_hijo(convertir_ast_a_formato_grafico(nodo.cond)); n.agregar_hijo(convertir_ast_a_formato_grafico(nodo.body)); return n
    if isinstance(nodo, PrintStmt):
        n = NodoAST("Print"); n.agregar_hijo(convertir_ast_a_formato_grafico(nodo.expr)); return n
    if isinstance(nodo, BinOp):
        label = f"Op:{nodo.op}"
        if getattr(nodo, "addr", None): label += f" [{nodo.addr}]"
        if getattr(nodo, "type", None): label += f" :{nodo.type}"
        n = NodoAST(label)
        n.agregar_hijo(convertir_ast_a_formato_grafico(nodo.left))
        n.agregar_hijo(convertir_ast_a_formato_grafico(nodo.right))
        return n
    if isinstance(nodo, Num):
        label = f"Num:{nodo.valor}"
        if getattr(nodo, "addr", None): label += f" [{nodo.addr}]"
        if getattr(nodo, "type", None): label += f" :{nodo.type}"
        return NodoAST(label)
    if isinstance(nodo, Id):
        label = f"Id:{nodo.nombre}"
        if getattr(nodo, "addr", None): label += f" [{nodo.addr}]"
        if getattr(nodo, "type", None): label += f" :{nodo.type}"
        return NodoAST(label)
    return NodoAST(type(nodo).__name__)

def dibujar_ast_en_arbol(nodo, archivo):
    fig, ax = plt.subplots(figsize=(16, 10)); ax.axis("off")
    def ancho(n):
        if not n.hijos: return 1
        return sum(ancho(h) for h in n.hijos)
    coords = {}
    def asignar_pos(n, x, y):
        w = ancho(n); cx = x + w / 2; coords[n] = (cx, y)
        offset = x
        for h in n.hijos:
            wh = ancho(h); asignar_pos(h, offset, y - 2); offset += wh
    asignar_pos(nodo, 0, 0)
    for padre in coords:
        x1, y1 = coords[padre]
        for hijo in padre.hijos:
            x2, y2 = coords[hijo]
            ax.plot([x1, x2], [y1, y2], color="black", linewidth=0.8)
    for node, (x, y) in coords.items():
        texto = node.texto if hasattr(node, "texto") else str(node)
        ax.text(x, y, texto, ha="center", va="center", fontsize=10, family="monospace",
                bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="black"))
    plt.savefig(archivo, dpi=200, bbox_inches="tight"); plt.close(fig)

def dibujar_texto_en_imagen(texto, archivo, anchura=12, altura=16, tamano=18):
    max_caracteres = 100
    lineas = texto.split("\n"); nuevas_lineas = []
    for linea in lineas:
        while len(linea) > max_caracteres:
            nuevas_lineas.append(linea[:max_caracteres]); linea = linea[max_caracteres:]
        nuevas_lineas.append(linea)
    texto_final = "\n".join(nuevas_lineas)
    fig = plt.figure(figsize=(anchura, altura)); plt.axis('off')
    fig.text(0.02, 0.98, texto_final, ha='left', va='top', family='monospace', fontsize=tamano)
    plt.savefig(archivo, bbox_inches='tight', dpi=200); plt.close(fig)

def dibujar_tabla_sim(ts,archivo):
    datos=ts.todas()
    if len(datos)==0:
        fig=plt.figure(figsize=(6,2))
        fig.text(0.01,0.99,"Tabla de simbolos vacia",ha='left',va='top',family='monospace',size=12)
        plt.axis('off'); plt.savefig(archivo,bbox_inches='tight'); plt.close(fig); return
    columnas=["Nombre","Tipo","Inicializado","Nivel"]
    filas=[]
    for e in datos: filas.append([str(e[0]),str(e[1]),"Sí" if e[2] else "No",str(e[3])])
    nrows=len(filas)
    fig=plt.figure(figsize=(6, max(2,nrows*0.5))); ax=fig.add_subplot(111); ax.axis('off')
    tabla=ax.table(cellText=filas, colLabels=columnas, loc='center')
    tabla.auto_set_font_size(False); tabla.set_fontsize(10); tabla.scale(1,1.3)
    plt.savefig(archivo, bbox_inches='tight', dpi=200); plt.close(fig)

# --------------------
# ETDS textual
# --------------------
def texto_etds():
    lines=[]
    lines.append("DECLARACION -> TIPO LIST_IDS { insertar cada id en TS con TIPO }")
    lines.append("ASIGNACION -> id = EXPR { comprobar id declarado; emit(id = EXPR.addr); TS.asignar(id) }")
    lines.append("IF_STMT -> if ( EXPR_REL ) STMT ELSE_PART { etiquetas y saltos }")
    lines.append("WHILE_STMT -> while ( EXPR_REL ) STMT { etiquetas y saltos }")
    lines.append("PRINT_STMT -> print ( EXPR ) { emit(print EXPR.addr) }")
    lines.append("EXPR/TERM/FACTOR -> reglas estándar. Num -> temporal; Id -> nombre; Op -> temp = left op right")
    return "\n".join(lines)

# --------------------
# MAIN ORQUESTADOR
# --------------------
def main():
    if len(sys.argv) < 2:
        print("Uso: python simbolos.py archivo_fuente.txt"); sys.exit(1)
    entrada = Path(sys.argv[1])
    if not entrada.exists():
        print("Archivo no encontrado:", entrada); sys.exit(1)
    # crear carpeta de salida
    out_dir = Path(f"out_{entrada.stem}")
    out_dir.mkdir(parents=True, exist_ok=True)

    src = entrada.read_text(encoding='utf-8')
    try:
        tokens = lex(src)
        parser = Parser(tokens)
        ast = parser.parse()
        ts = TablaSimbolos()
        gen = Generador3D()
        gen.generar(ast, ts)

        # Guardar código 3 direcciones
        codigo_file = out_dir / "codigo_3dir.txt"
        with codigo_file.open("w", encoding="utf-8") as f:
            for linea in gen.codigo: f.write(linea + "\n")

        # Guardar ETDS
        Path(out_dir / "ETDS.txt").write_text(texto_etds(), encoding="utf-8")

        # Guardar tabla de símbolos (CSV)
        ts_file = out_dir / "tabla_simbolos.csv"
        filas = ts.todas()
        with ts_file.open("w", encoding="utf-8", newline='') as csvfile:
            w = csv.writer(csvfile); w.writerow(["Identificador","Tipo","Inicializado","Nivel"])
            for r in filas: w.writerow([r[0], r[1], "Sí" if r[2] else "No", r[3]])

        # AST decorado -> PNG
        ast_graf = convertir_ast_a_formato_grafico(ast)
        dibujar_ast_en_arbol(ast_graf, out_dir / "AST_decorado.png")

        # Imágenes auxiliares (tabla y código)
        dibujar_tabla_sim(ts, out_dir / "tabla_simbolos.png")
        dibujar_texto_en_imagen("\n".join(gen.codigo), out_dir / "codigo_3dir.png", anchura=6, altura=8, tamano=10)

        print("Generado dentro de", out_dir)
        print("  - AST_decorado.png")
        print("  - tabla_simbolos.csv (.png también)")
        print("  - ETDS.txt")
        print("  - codigo_3dir.txt (.png también)")
    except Exception as e:
        print("Error durante procesamiento:", str(e)); sys.exit(1)

if __name__ == '__main__':
    main()
