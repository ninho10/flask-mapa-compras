
from flask import Flask, request, redirect, render_template_string
import mysql.connector
from datetime import datetime
import os

app = Flask(__name__)

STYLE_CSS = """
body {
        font-family: Arial, sans-serif;
        background: #f9f9f9;
        padding: 30px;
}
.container {
        max-width: 700px;
        margin: auto;
        background: white;
        padding: 20px;
        border-radius: 10px;
        box-shadow: 0 0 10px rgba(0, 0, 0, 0.1);
}
form {
        display: flex;
        flex-direction: column;
}
label {
        margin-top: 10px;
}
input,
select,
button {
        padding: 8px;
        margin-top: 5px;
        border: 1px solid #ccc;
        border-radius: 5px;
}
button {
        margin-top: 15px;
        background-color: #007bff;
        color: white;
        cursor: pointer;
}
button:hover {
        background-color: #0056b3;
}
"""

INDEX_HTML = """
<!DOCTYPE html>
<html lang="pt-br">
<head>
    <meta charset="UTF-8" />
    <title>Mapa de Compras</title>
    <style>{{ css }}</style>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
</head>
<body>
    <div class="container">
        <h1>Registrar Pedido</h1>
        <form method="POST" action="/registrar">
            <label>Empresa:</label>
            <select name="empresa">
                <option>Hay Up</option>
                <option>Skypaper</option>
                <option>Upskin</option>
                <option>Zoop</option>
                <option>Semax</option>
                <option>Clio</option>
            </select>

            <label>Tipo:</label>
            <select name="tipo">
                <option>Unidade</option>
                <option>Caixa</option>
            </select>

            <label>Quantidade:</label>
            <input type="number" name="quantidade" required />

            <label>Unidade (R$):</label>
            <input type="number" step="0.01" name="unidade" required />

            <label>Pedido:</label>
            <input type="text" name="pedido" required />

            <button type="submit">Registrar</button>
        </form>

        <h2>Gastos por Empresa</h2>
        <ul>
            {% for empresa, total in gastos.items() %}
            <li><strong>{{ empresa }}:</strong> R$ {{ '%.2f'|format(total) }}</li>
            {% endfor %}
        </ul>

        <h2>Produtos mais pedidos</h2>
        <canvas id="grafico"></canvas>
    </div>

    <script>
        const ctx = document.getElementById('grafico').getContext('2d');
        const grafico = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: {{ produtos | tojson }},
                datasets: [{
                    label: 'Total Pedidos (R$)',
                    data: {{ quantidades | tojson }},
                    backgroundColor: 'rgba(54, 162, 235, 0.5)',
                    borderColor: 'rgba(54, 162, 235, 1)',
                    borderWidth: 1
                }]
            },
            options: {
                scales: {
                    y: { beginAtZero: true }
                }
            }
        });
    </script>
</body>
</html>
"""

def get_db_connection():
    return mysql.connector.connect(
        host="clio_onde.mysql.dbaas.com.br",
        user="clio_onde",
        password="Clio#@!123",
        database="clio_onde"
    )

@app.route("/", methods=["GET"])
def index():
    try:
        data_filtro = request.args.get("data")
        conn = get_db_connection()
        cursor = conn.cursor()

        query = "SELECT empresa, tipo, quantidade, unidade, pedido, data FROM dadospedidos"
        params = ()
        if data_filtro:
            query += " WHERE data = %s"
            params = (data_filtro,)
        cursor.execute(query, params)
        pedidos = cursor.fetchall()

        gastos = {}
        for empresa, _, quantidade, unidade, _, _ in pedidos:
            total = quantidade * unidade
            gastos[empresa] = gastos.get(empresa, 0) + total

        cursor.execute("SELECT pedido, SUM(quantidade * unidade) FROM dadospedidos GROUP BY pedido")
        produtos_raw = cursor.fetchall()
        produtos = [p[0] for p in produtos_raw]
        quantidades = [p[1] for p in produtos_raw]

        cursor.close()
        conn.close()

        return render_template_string(INDEX_HTML, gastos=gastos, produtos=produtos, quantidades=quantidades, css=STYLE_CSS)
    
    except Exception as e:
        return f"<h1>Erro interno:</h1><pre>{e}</pre>", 500

@app.route("/registrar", methods=["POST"])
def registrar():
    try:
        empresa = request.form["empresa"]
        tipo = request.form["tipo"]
        quantidade = int(request.form["quantidade"])
        unidade = float(request.form["unidade"])
        pedido = request.form["pedido"]
        data = datetime.now().strftime("%Y-%m-%d")

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO dadospedidos 
            (empresa, tipo, quantidade, unidade, pedido, data) 
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (empresa, tipo, quantidade, unidade, pedido, data))

        conn.commit()
        cursor.close()
        conn.close()

        return redirect("/")
    
    except Exception as e:
        return f"<h1>Erro interno ao registrar:</h1><pre>{e}</pre>", 500

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
