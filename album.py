import os
import json
import asyncio
import threading
import customtkinter as ctk
from telethon import TelegramClient

# Configura o tema visual da janela
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

CONFIG_FILE = "config.json"

class UserbotApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Gerenciador de Álbuns - Telegram Userbot")
        self.geometry("540x670")
        self.resizable(False, False)

        self.lbl_title = ctk.CTkLabel(self, text="Copiador de Álbuns", font=ctk.CTkFont(size=20, weight="bold"))
        self.lbl_title.pack(pady=(20, 10))

        self.input_api_id, self.btn_toggle_id = self.criar_campo_protegido("API ID:", "Ex: 35035118")
        self.input_api_hash, self.btn_toggle_hash = self.criar_campo_protegido("API Hash:", "Ex: 5a7041dd686960c533269ad4dbc05ce0")

        self.input_origem = self.criar_campo("ID Canal Origem:", "Ex: -1003655691748")
        self.input_destino = self.criar_campo("ID Meu Canal (Destino):", "Ex: -1003628459775")
        self.input_limite = self.criar_campo("Limite de Álbuns:", "Ex: 5")

        self.btn_iniciar = ctk.CTkButton(self, text="Iniciar Copia", command=self.iniciar_processo, font=ctk.CTkFont(weight="bold"))
        self.btn_iniciar.pack(pady=20)

        self.txt_log = ctk.CTkTextbox(self, width=480, height=150)
        self.txt_log.pack(pady=(0, 20))

        self.carregar_configuracoes()

    def criar_campo(self, label_text, placeholder):
        frame = ctk.CTkFrame(self, fg_color="transparent")
        frame.pack(fill="x", padx=30, pady=5)
        
        lbl = ctk.CTkLabel(frame, text=label_text, width=150, anchor="w")
        lbl.pack(side="left")
        
        entry = ctk.CTkEntry(frame, placeholder_text=placeholder, width=300)
        entry.pack(side="right")
        return entry

    def criar_campo_protegido(self, label_text, placeholder):
        frame = ctk.CTkFrame(self, fg_color="transparent")
        frame.pack(fill="x", padx=30, pady=5)
        
        lbl = ctk.CTkLabel(frame, text=label_text, width=150, anchor="w")
        lbl.pack(side="left")
        
        entry = ctk.CTkEntry(frame, placeholder_text=placeholder, width=245, show="*")
        entry.pack(side="left", padx=(5, 5))

        btn_toggle = ctk.CTkButton(
            frame, 
            text="👁️", 
            width=45, 
            fg_color="transparent", 
            border_width=1,
            command=lambda: self.toggle_senha(entry, btn_toggle)
        )
        btn_toggle.pack(side="right")

        return entry, btn_toggle

    def toggle_senha(self, entry, btn):
        if entry.cget("show") == "*":
            entry.configure(show="")
            btn.configure(fg_color="#3B82F6")
        else:
            entry.configure(show="*")
            btn.configure(fg_color="transparent")

    def log(self, mensagem):
        self.txt_log.insert("end", f"{mensagem}\n")
        self.txt_log.see("end")

    def salvar_configuracoes(self, api_id, api_hash, origem, destino, limite):
        dados = {
            "api_id": api_id,
            "api_hash": api_hash,
            "origem": origem,
            "destino": destino,
            "limite": limite
        }
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(dados, f, indent=4)

    def carregar_configuracoes(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    dados = json.load(f)
                    
                    self.input_api_id.insert(0, str(dados.get("api_id", "")))
                    self.input_api_hash.insert(0, str(dados.get("api_hash", "")))
                    self.input_origem.insert(0, str(dados.get("origem", "")))
                    self.input_destino.insert(0, str(dados.get("destino", "")))
                    self.input_limite.insert(0, str(dados.get("limite", "")))
                    
                self.log("Configurações salvas carregadas com sucesso!")
            except Exception as e:
                self.log(f"Erro ao carregar configurações: {e}")
        else:
            self.log("Nenhuma configuração salva. Preencha os campos e inicie.")

    def iniciar_processo(self):
        self.btn_iniciar.configure(state="disabled")
        threading.Thread(target=self.executar_telethon, daemon=True).start()

    def executar_telethon(self):
        try:
            api_id = int(self.input_api_id.get().strip())
            api_hash = self.input_api_hash.get().strip()
            canal_origem = int(self.input_origem.get().strip())
            meu_canal = int(self.input_destino.get().strip())
            limite_albuns = int(self.input_limite.get().strip())

            # Salva os valores atualizados no config.json
            self.salvar_configuracoes(api_id, api_hash, canal_origem, meu_canal, limite_albuns)

            asyncio.run(self.rotina_copiar(api_id, api_hash, canal_origem, meu_canal, limite_albuns))

        except Exception as e:
            self.log(f"[ERRO]: {e}")
            self.btn_iniciar.configure(state="normal")

    async def rotina_copiar(self, api_id, api_hash, origem, destino, limite):
        client = TelegramClient('sessao_userbot', api_id, api_hash)
        
        self.log("Conectando ao Telegram...")
        await client.start()
        self.log(f"Buscando os últimos {limite} álbuns...")

        albuns = {}

        async for message in client.iter_messages(origem):
            if message.grouped_id and message.media:
                g_id = message.grouped_id

                if g_id not in albuns and len(albuns) >= limite:
                    break

                if g_id not in albuns:
                    albuns[g_id] = {'midias': [], 'caption': ""}

                albuns[g_id]['midias'].append(message.media)

                if message.text and not albuns[g_id]['caption']:
                    albuns[g_id]['caption'] = message.text

        self.log(f"Encontrados {len(albuns)} álbuns. Enviando...")

        contador = 0
        for g_id, dados in reversed(list(albuns.items())):
            try:
                midias_ordenadas = list(reversed(dados['midias']))
                await client.send_file(
                    destino,
                    file=midias_ordenadas,
                    caption=dados['caption']
                )
                contador += 1
                self.log(f"Álbum [{contador}/{len(albuns)}] enviado!")
                await asyncio.sleep(5)

            except Exception as e:
                self.log(f"Erro no álbum {g_id}: {e}")
                await asyncio.sleep(10)

        self.log("Processo concluído com sucesso!")
        await client.disconnect()
        self.btn_iniciar.configure(state="normal")

if __name__ == "__main__":
    app = UserbotApp()
    app.mainloop()
