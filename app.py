from flask import Flask, request, redirect, url_for, render_template_string
from datetime import datetime, timezone, timedelta
import json, os, base64

app = Flask(__name__)
ARQUIVO = "estoque.json"
itens = []
proximo_id = [1]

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
            itens.clear()
            itens.extend(d.get("itens", []))
            proximo_id[0] = d.get("proximo_id", 1)
        except:
            pass

carregar()

def foto_para_base64(arquivo):
    if arquivo and arquivo.filename:
        dados = arquivo.read()
        tipo = arquivo.mimetype or "image/jpeg"
        return f"data:{tipo};base64," + base64.b64encode(dados).decode()
    return ""

@app.route("/")
def index():
    tipos = ["Teclado", "Mouse", "PC", "Monitor", "Outro"]
    filtro = request.args.get("filtro", "Todos")
    html = f"""
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
    *{{box-sizing:border-box}} body{{font-family:Arial; background:#5C2E12; margin:0; padding:0}}
    .box{{max-width:700px; margin:0 auto; padding:12px}}
    .titulo{{color:white; text-align:center; font-size:22px; font-weight:bold; margin:10px 0}}
    .resumo{{display:flex; flex-wrap:wrap; gap:6px; margin-bottom:10px}}
    .resumo div{{background:white; border-radius:8px; padding:8px; flex:1 1 30%; text-align:center; font-size:13px}}
    .card{{background:white; border-radius:10px; padding:12px; margin-bottom:10px}}
    .card img{{width:100%; border-radius:8px; margin:8px 0}}
    input,select,textarea{{width:100%; padding:10px; margin:4px 0; border:1px solid #ccc; border-radius:6px; font-size:15px}}
    button{{width:100%; padding:11px; border:none; border-radius:6px; font-weight:bold; font-size:15px; cursor:pointer}}
    .botoes{{display:flex; gap:6px; margin-top:8px}} .botoes form{{flex:1}}
    .badge{{padding:4px 10px; border-radius:20px; font-weight:bold; font-size:12px; color:white}}
    .filtros{{display:flex; flex-wrap:wrap; gap:6px; margin-bottom:10px}}
    .filtros a{{background:white; color:#5C2E12; padding:8px 12px; border-radius:20px; text-decoration:none; font-weight:bold; font-size:13px}}
    </style>
    <div class="box">
    <div class="titulo">BALANCO DE ESTOQUE - TI</div>
    <div class="resumo">
    """
    for t in tipos:
        total = sum([i['quantidade'] for i in itens if i['tipo'] == t and i['status'] == 'Em estoque'])
        html += f"<div><b>{t}</b><br>Em estoque: {total}</div>"
    total_aprov = sum([i['quantidade'] for i in itens if i['status'] == 'Aproveitado'])
    total_desc = sum([i['quantidade'] for i in itens if i['status'] == 'Descarte'])
    html += f"""
    <div style="background:#d4edda;"><b>Aproveitados</b><br>{total_aprov}</div>
    <div style="background:#f8d7da;"><b>Descartes</b><br>{total_desc}</div>
    </div>
    <div class="filtros">
      <a href="/?filtro=Todos">Todos</a>
      <a href="/?filtro=Em estoque">Em estoque</a>
      <a href="/?filtro=Aproveitado">Aproveitados</a>
      <a href="/?filtro=Descarte">Descartes</a>
    </div>
    <div class="card">
      <b>Cadastrar item</b>
      <form action="/cadastrar" method="post" enctype="multipart/form-data">
        <select name="tipo" required>
          <option>Teclado</option><option>Mouse</option><option>PC</option><option>Monitor</option><option>Outro</option>
        </select>
        <input name="descricao" placeholder="Descricao ex: Teclado Dell preto" required>
        <input name="quantidade" type="number" min="1" value="1" required>
        <select name="status">
          <option>Em estoque</option><option>Aproveitado</option><option>Descarte</option>
        </select>
        <textarea name="motivo" placeholder="Motivo do descarte ou observacao (se for descarte, explique o porque)"></textarea>
        <label style="font-size:13px; font-weight:bold;">Foto do item:</label>
        <input name="foto" type="file" accept="image/*" capture="environment">
        <button style="background:#00aaff; color:white;">Salvar no estoque</button>
      </form>
    </div>
    """
    for i in itens:
        if filtro != "Todos" and i['status'] != filtro:
            continue
        cor = "#28a745" if i['status'] == "Em estoque" else "#00aaff" if i['status'] == "Aproveitado" else "#dc3545"
        foto_html = f"<img src='{i['foto']}'>" if i.get('foto') else ""
        motivo_html = f"<div style='background:#fff3cd; padding:8px; border-radius:6px;'><b>Motivo:</b> {i['motivo']}</div>" if i.get('motivo') else ""
        html += f"""
        <div class="card">
          <b style="font-size:17px;">{i['tipo']} - {i['descricao']}</b><br>
          Quantidade: {i['quantidade']} | Data: {i['data']}<br>
          <span class="badge" style="background:{cor};">{i['status']}</span>
          {foto_html}
          {motivo_html}
          <div class="botoes">
            <form action="/status/{i['id']}/Aproveitado" method="post"><button style="background:#00aaff; color:white;">Aproveitar</button></form>
            <form action="/status/{i['id']}/Descarte" method="post"><button style="background:#dc3545; color:white;">Descartar</button></form>
          </div>
          <form action="/excluir/{i['id']}" method="post" style="margin-top:6px;"><button style="background:#333; color:white;">Excluir</button></form>
        </div>
        """
    html += "</div>"
    return render_template_string(html)

@app.route("/cadastrar", methods=["POST"])
def cadastrar():
    itens.append({
        "id": proximo_id[0],
        "tipo": request.form['tipo'],
        "descricao": request.form['descricao'],
        "quantidade": int(request.form['quantidade']),
        "status": request.form['status'],
        "motivo": request.form.get('motivo', '').strip(),
        "foto": foto_para_base64(request.files.get('foto')),
        "data": hora_brasil().strftime('%d/%m/%Y %H:%M')
    })
    proximo_id[0] += 1
    salvar()
    return redirect(url_for('index'))

@app.route("/status/<int:id>/<status>", methods=["POST"])
def mudar_status(id, status):
    for i in itens:
        if i['id'] == id:
            i['status'] = status
            break
    salvar()
    return redirect(url_for('index'))

@app.route("/excluir/<int:id>", methods=["POST"])
def excluir(id):
    global itens
    itens = [i for i in itens if i['id'] != id]
    salvar()
    return redirect(url_for('index'))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
