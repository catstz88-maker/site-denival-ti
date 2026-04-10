import os
import urllib.parse
from flask import Flask, render_template, request, jsonify

from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

app = Flask(__name__)

# 🔐 SUA CHAVE
GROQ_API_KEY = os.environ.get("GROQ_API_KEY")
# 🧠 MEMÓRIA
memoria = {}

# 🤖 IA
llm = ChatGroq(
    groq_api_key=GROQ_API_KEY,
    model_name="llama-3.1-8b-instant",
    temperature=0.3
)

# 🔍 DETECTAR INTENÇÃO
def detectar_intencao(msg):
    msg = msg.lower()

    if any(p in msg for p in ["não liga", "erro", "internet", "lento", "problema"]):
        return "problema"
    elif any(p in msg for p in ["orçamento", "preço", "valor"]):
        return "orcamento"
    elif any(p in msg for p in ["suporte", "ajuda", "técnico"]):
        return "suporte"
    else:
        return "geral"


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/ask', methods=['POST'])
def ask():
    data = request.json
    user_id = data.get("user_id", "default")
    msg = data.get("message")

    # 🧠 INICIAR MEMÓRIA
    if user_id not in memoria:
        memoria[user_id] = {
            "etapa": "inicio",
            "nome": None,
            "telefone": None,
            "problema": None
        }

    estado = memoria[user_id]
    intencao = detectar_intencao(msg)

    # 🔧 PROBLEMA TÉCNICO
    if intencao == "problema" and estado["etapa"] == "inicio":
        return jsonify({
            "response": "Vamos tentar rápido:<br>1. Reinicia o equipamento.<br>2. Verifica os cabos.<br><br>Testa aí e me avisa se resolveu."
        })

    # 📞 SUPORTE / ORÇAMENTO
    if intencao in ["suporte", "orcamento"] or estado["etapa"] != "inicio":

        if estado["etapa"] == "inicio":
            estado["etapa"] = "nome"
            return jsonify({"response": "Beleza, vou abrir um chamado.<br><br>Qual seu nome completo?"})

        elif estado["etapa"] == "nome":
            estado["nome"] = msg
            estado["etapa"] = "telefone"
            return jsonify({"response": "Me passa seu WhatsApp com DDD?"})

        elif estado["etapa"] == "telefone":
            estado["telefone"] = msg
            estado["etapa"] = "problema"
            return jsonify({"response": "Descreve em uma linha o problema ou serviço."})

        elif estado["etapa"] == "problema":
            estado["problema"] = msg

            # 📲 MENSAGEM WHATSAPP
            texto = f"Novo Chamado\nNome: {estado['nome']}\nTelefone: {estado['telefone']}\nProblema: {estado['problema']}"
            link = "https://wa.me/5566981289787?text=" + urllib.parse.quote(texto)

            # 🔄 RESET MEMÓRIA
            memoria[user_id] = {
                "etapa": "inicio",
                "nome": None,
                "telefone": None,
                "problema": None
            }

            # ✅ BOTÃO BONITO
            return jsonify({
                "response": f"""
Chamado aberto com sucesso! 🚀<br><br>

<a href="{link}" target="_blank" 
style="
background:linear-gradient(90deg,#22c55e,#4ade80);
color:#000;
padding:12px 20px;
border-radius:12px;
font-weight:bold;
text-decoration:none;
display:inline-block;
box-shadow:0 0 15px rgba(34,197,94,0.7);
font-family:sans-serif;
">
📲 ENVIAR PARA WHATSAPP
</a>
"""
            })

    # 🤖 FALLBACK IA
    try:
        prompt = ChatPromptTemplate.from_messages([
            ("system", "Você é um suporte técnico direto e curto."),
            ("human", "{msg}")
        ])

        chain = prompt | llm | StrOutputParser()
        resposta = chain.invoke({"msg": msg})

        return jsonify({"response": resposta})

    except Exception as e:
        print("ERRO IA:", e)
        return jsonify({"response": "Erro no sistema. Fale direto no WhatsApp."})


if __name__ == '__main__':
    app.run(debug=True)