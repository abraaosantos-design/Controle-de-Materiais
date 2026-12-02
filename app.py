from flask import Flask, request, redirect, url_for, render_template_string, make_response
from datetime import datetime, timezone, timedelta
import json, os, base64

app = Flask(__name__)
ARQUIVO = "estoque.json"
itens = []
proximo_id = [1]

TIPOS = ["Teclado Novo","Teclado Usado","Mouse Novo","Mouse Usado","PC","Monitor","Fonte de PC","Fonte de Chromebook","Outro"]
UNIDADES = ["01-Unidade Colegio","02-Creche Vila da Penha","03-Escola Vila da Penha","04-Escola Cachambi","05-Unidade Vila Isabel","06-Creche Cachambi","07-Unidade Vila Valqueire - Quiririm","08-Unidade Vila Valqueire - Center"]

def hora_brasil():
    return (datetime.now(timezone.utc) - timedelta(hours=3)).replace(tzinfo=None)

def salvar():
    with open(ARQUIVO, "w", encoding="utf-8") as f:
        json.dump({"itens": itens, "proximo_id": proximo_id[0]}, f, ensure_ascii=False)

def carregar():
    if os.path.exists(ARQUIVO):
        try:
            with open(ARQUIVO, "r", encoding="utf-8") as f:
                d = json.load(f)
            itens.clear(); itens.extend(d.get("itens", [])); proximo_id[0] = d.get("proximo_id", 1)
        except: pass

carregar()

def foto_para_base64(arquivo):
    if arquivo and arquivo.filename:
        return f"data:{arquivo.mimetype or 'image/jpeg'};base64," + base64.b64encode(arquivo.read()).decode()
    return ""

@app.route("/")
def index():
    filtro = request.args.get("filtro", "Todos")
    filtro_unidade = request.args.get("unidade", "Todas")
    opcoes_tipo = "".join([f"<option>{t}</option>" for t in TIPOS])
    opcoes_unidade = "".join([f"<option>{u}</option>" for u in UNIDADES])
    html = f"""
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
    *{{box-sizing:border-box}} body{{font-family:Arial; background:#5C2E12; margin:0}}
    .box{{max-width:700px; margin:0 auto; padding:12px}}
    .titulo{{color:white; text-align:center; font-size:22px; font-weight:bold; margin:10px 0}}
    .resumo{{display:flex; flex-wrap:wrap; gap:6px; margin-bottom:10px}}
    .resumo div{{background:white; border-radius:8px; padding:8px; flex:1 1 30%; text-align:center; font-size:13px}}
    .card{{background:white; border-radius:10px; padding:12px; margin-bottom:10px}}
    .card img{{width:100%; border-radius:8px; margin:8px 0}}
    input,select,textarea{{width:100%; padding:10px; margin:4px 0; border:1px solid #ccc; border-radius:6px; font-size:15px}}
    button{{width:100%; padding:11px; border:none; border-radius:6px; font-weight:bold; font-size:15px}}
    .botoes{{display:flex; gap:6px; margin-top:8px}} .botoes form{{flex:1}}
    .badge{{padding:4px 10px; border-radius:20px; font-weight:bold; font-size:12px; color:white}}
    .filtros{{display:flex; flex-wrap:wrap; gap:6px; margin-bottom:10px}}
    .filtros a{{background:white; color:#5C2E12; padding:8px 12px; border-radius:20px; text-decoration:none; font-weight:bold; font-size:13px}}
    .secao{{color:white; font-weight:bold; font-size:16px; margin:14px 0 8px 0}}
    .qtd{{display:flex; gap:6px; align-items:center; margin-top:10px; background:#f2f2f2; padding:8px; border-radius:8px}}
    .qtd a{{flex:1; text-align:center; padding:12px; border-radius:6px; color:white; font-weight:bold; font-size:18px; text-decoration:none}}
    .qtd span{{flex:1; text-align:center; font-weight:bold; font-size:20px}}
    </style>
    <div class="box"><div class="titulo">BALANCO DE ESTOQUE - TI</div>
    <div class="secao">Resumo por unidade</div><div class="resumo">
    """
    for u in UNIDADES:
        total_u = sum([i['quantidade'] for i in itens if i.get('unidade') == u and i['status'] in ('Estoque Novo','Reutilizavel')])
        desc_u = sum([i['quantidade'] for i in itens if i.get('unidade') == u and i['status'] == 'Descarte'])
        html += f"<div><b>{u}</b><br>Em estoque: {total_u}<br>Descartes: {desc_u}</div>"
    html += "</div><div class='secao'>Resumo geral por item</div><div class='resumo'>"
    for t in TIPOS:
        total = sum([i['quantidade'] for i in itens if i['tipo'] == t and i['status'] in ('Estoque Novo','Reutilizavel')])
        html += f"<div><b>{t}</b><br>Em estoque: {total}</div>"
    total_novo = sum([i['quantidade'] for i in itens if i['status'] == 'Estoque Novo'])
    total_reut = sum([i['quantidade'] for i in itens if i['status'] == 'Reutilizavel'])
    total_desc = sum([i['quantidade'] for i in itens if i['status'] == 'Descarte'])
    html += f"""
    <div style="background:#d4edda;"><b>Estoque Novo</b><br>{total_novo}</div>
    <div style="background:#cce5ff;"><b>Reutilizaveis</b><br>{total_reut}</div>
    <div style="background:#f8d7da;"><b>Descartes</b><br>{total_desc}</div></div>
    <div class="filtros">
      <a href="/?filtro=Todos&unidade=Todas">Todos</a>
      <a href="/?filtro=Estoque Novo&unidade={filtro_unidade}">Estoque Novo</a>
      <a href="/?filtro=Reutilizavel&unidade={filtro_unidade}">Reutilizaveis</a>
      <a href="/?filtro=Descarte&unidade={filtro_unidade}">Descartes</a>
    </div><div class="filtros">
    """
    for u in UNIDADES:
        html += f"<a href='/?filtro={filtro}&unidade={u}'>{u}</a>"
    html += f"""
    </div>
    <div class="card"><b>Cadastrar item</b>
      <form action="/cadastrar" method="post" enctype="multipart/form-data">
        <select name="unidade" required><option value="">Selecione a Unidade</option>{opcoes_unidade}</select>
        <select name="tipo" id="tipoSelect" onchange="verificarPC()" required>{opcoes_tipo}</select>
        <input name="descricao" placeholder="Descricao ex: Teclado Dell preto" required>
        <input name="serial" id="serialInput" placeholder="Numero de serial do PC">
        <input name="quantidade" type="number" min="1" value="1" required>
        <select name="status" required><option>Estoque Novo</option><option>Reutilizavel</option><option>Descarte</option></select>
        <textarea name="motivo" placeholder="Motivo do descarte ou observacao"></textarea>
        <label style="font-size:13px; font-weight:bold;">Foto do item:</label>
        <input name="foto" type="file" accept="image/*" capture="environment">
        <button style="background:#00aaff; color:white;">Salvar no estoque</button>
      </form>
    </div>
    <script>
    function verificarPC(){{var t=document.getElementById('tipoSelect').value;var s=document.getElementById('serialInput');if(t=='PC'){{s.placeholder='Numero de serial do PC - obrigatorio';s.required=true;s.style.border='2px solid #00aaff';}}else{{s.placeholder='Numero de serial (se tiver)';s.required=false;s.style.border='1px solid #ccc';}}}}
    verificarPC();
    </script>
    """
    for i in itens:
        if filtro != "Todos" and i['status'] != filtro: continue
        if filtro_unidade != "Todas" and i.get('unidade','') != filtro_unidade: continue
        cor = "#28a745" if i['status'] == "Estoque Novo" else "#00aaff" if i['status'] == "Reutilizavel" else "#dc3545"
        foto_html = f"<img src='{i['foto']}'>" if i.get('foto') else ""
        motivo_html = f"<div style='background:#fff3cd; padding:8px; border-radius:6px;'><b>Motivo:</b> {i['motivo']}</div>" if i.get('motivo') else ""
        serial_html = f"<br>Serial: <b>{i['serial']}</b>" if i.get('serial') else ""
        html += f"""
        <div class="card">
          <b style="font-size:17px;">{i['tipo']} - {i['descricao']}</b>{serial_html}<br>
          Unidade: <b>{i.get('unidade','Sem unidade')}</b><br>
          Data: {i['data']}<br>
          <span class="badge" style="background:{cor};">{i['status']}</span>
          {foto_html}{motivo_html}
          <div class="qtd">
            <a href="/quantidade/{i['id']}/menos" style="background:#dc3545;">-1</a>
            <span>{i['quantidade']}</span>
            <a href="/quantidade/{i['id']}/mais" style="background:#28a745;">+1</a>
          </div>
          <form action="/quantidade/{i['id']}/definir" method="post" style="display:flex; gap:6px; margin-top:6px;">
            <input name="nova_quantidade" type="number" min="0" value="{i['quantidade']}" style="text-align:center;">
            <button style="background:#5C2E12; color:white; flex:1;">Salvar Qtd</button>
          </form>
          <div class="botoes">
            <form action="/status/{i['id']}/Estoque Novo" method="post"><button style="background:#28a745; color:white;">Estoque Novo</button></form>
            <form action="/status/{i['id']}/Reutilizavel" method="post"><button style="background:#00aaff; color:white;">Reutilizavel</button></form>
            <form action="/status/{i['id']}/Descarte" method="post"><button style="background:#dc3545; color:white;">Descartar</button></form>
          </div>
          <form action="/excluir/{i['id']}" method="post" style="margin-top:6px;"><button style="background:#333; color:white;">Excluir</button></form>
        </div>
        """
    html += "</div>"
    resp = make_response(render_template_string(html))
    resp.headers["Cache-Control"] = "no-store"
    return resp

@app.route("/cadastrar", methods=["POST"])
def cadastrar():
    itens.append({"id": proximo_id[0], "unidade": request.form['unidade'], "tipo": request.form['tipo'], "descricao": request.form['descricao'], "serial": request.form.get('serial','').strip(), "quantidade": int(request.form['quantidade']), "status": request.form['status'], "motivo": request.form.get('motivo','').strip(), "foto": foto_para_base64(request.files.get('foto')), "data": hora_brasil().strftime('%d/%m/%Y %H:%M')})
    proximo_id[0] += 1; salvar(); return redirect(url_for('index'))

@app.route("/quantidade/<int:id>/<acao>", methods=["GET","POST"])
def mudar_quantidade(id, acao):
    for i in itens:
        if i['id'] == id:
            if acao == "mais": i['quantidade'] += 1
            elif acao == "menos" and i['quantidade'] > 0: i['quantidade'] -= 1
            elif acao == "definir":
                try:
                    nova = int(request.form.get('nova_quantidade', i['quantidade']))
                    if nova >= 0: i['quantidade'] = nova
                except: pass
            break
    salvar(); return redirect(url_for('index'))

@app.route("/status/<int:id>/<status>", methods=["POST"])
def mudar_status(id, status):
    for i in itens:
        if i['id'] == id: i['status'] = status; break
    salvar(); return redirect(url_for('index'))

@app.route("/excluir/<int:id>", methods=["POST"])
def excluir(id):
    global itens
    itens = [i for i in itens if i['id'] != id]
    salvar(); return redirect(url_for('index'))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
