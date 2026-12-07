import threading
import urllib.parse
import webbrowser
from tkinter import filedialog, messagebox
import customtkinter as ctk
from ai_assistant import AIAssistant
from auth import AuthManager
from xml_services import XMLParser
from datetime import datetime 

try:
    from pdf_generator import PDFGenerator
except ImportError:

    class PDFGenerator:

        @staticmethod
        def gerar_orcamento(cli_info, itens, total, vendedor=""):
            pass

        @staticmethod
        def gerar_requisicao(
            cli_info, itens, total, vendedor="", num_req="0001"
        ):
            pass

        @staticmethod
        def gerar_extrato_quinzenal(
            nome_cliente, reqs_pendentes, total_acumulado
        ):
            pass

        @staticmethod
        def gerar_cupom_termico(cli_info, itens, total, vendedor="", num_req="0001"):
            pass


# ==============================================================================
# VIEW: INDICADORES E CAIXA
# ==============================================================================
class RelatoriosView(ctk.CTkFrame):

    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.auth = AuthManager()

        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.pack(fill="x", pady=(0, 15))

        self.header_label = ctk.CTkLabel(
            header_frame,
            text="Indicadores Financeiros & Controle de Caixa",
            font=ctk.CTkFont(size=22, weight="bold"),
            anchor="w",
        )
        self.header_label.pack(side="left")

        self.btn_zerar = ctk.CTkButton(
            header_frame,
            text="🧹 Zerar Caixa",
            fg_color="#E74C3C",
            hover_color="#C0392B",
            width=120,
            command=self._confirmar_zerar_caixa,
        )
        self.btn_zerar.pack(side="right")

        self.content_frame = None
        self._render_conteudo()

    def _confirmar_zerar_caixa(self):
        if messagebox.askyesno(
            "Atenção!",
            "Tem certeza que deseja ZERAR todo o faturamento?\n\nEsta ação não poderá ser desfeita!",
        ):
            sucesso, msg = self.auth.zerar_caixa_e_indicadores()
            if sucesso:
                messagebox.showinfo("Sucesso", msg)
                self._render_conteudo()
            else:
                messagebox.showerror("Erro", msg)

    def _render_conteudo(self):
        if self.content_frame is not None:
            self.content_frame.destroy()
        self.content_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.content_frame.pack(fill="both", expand=True)

        metricas = self.auth.obter_metricas_dashboard()
        cards_frame = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        cards_frame.pack(fill="x", pady=10)
        cards_frame.grid_columnconfigure((0, 1), weight=1)

        card_fat = ctk.CTkFrame(cards_frame, corner_radius=10, fg_color="#1E8449")
        card_fat.grid(row=0, column=0, padx=10, pady=10, sticky="ew")
        ctk.CTkLabel(
            card_fat,
            text="FATURAMENTO TOTAL ACUMULADO",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="white",
        ).pack(anchor="w", padx=15, pady=(15, 5))
        ctk.CTkLabel(
            card_fat,
            text=f"R$ {metricas.get('faturamento', 0.0):.2f}",
            font=ctk.CTkFont(size=26, weight="bold"),
            text_color="white",
        ).pack(anchor="w", padx=15, pady=(0, 15))

        card_vendas = ctk.CTkFrame(cards_frame, corner_radius=10, fg_color="#2980B9")
        card_vendas.grid(row=0, column=1, padx=10, pady=10, sticky="ew")
        ctk.CTkLabel(
            card_vendas,
            text="TOTAL DE VENDAS FINALIZADAS",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="white",
        ).pack(anchor="w", padx=15, pady=(15, 5))
        ctk.CTkLabel(
            card_vendas,
            text=f"{metricas.get('total_vendas', 0)} Pedidos",
            font=ctk.CTkFont(size=26, weight="bold"),
            text_color="white",
        ).pack(anchor="w", padx=15, pady=(0, 15))

        ctk.CTkLabel(
            self.content_frame,
            text="⚠️ Alerta: Peças com Estoque Mínimo / Crítico",
            font=ctk.CTkFont(size=16, weight="bold"),
            anchor="w",
        ).pack(fill="x", pady=(20, 10))

        table_frame = ctk.CTkFrame(self.content_frame, corner_radius=10)
        table_frame.pack(fill="both", expand=True, pady=10)
        table_frame.grid_columnconfigure((0, 1, 2, 3, 4), weight=1)

        headers = [
            "ID",
            "Código",
            "Descrição da Peça",
            "Estoque Atual",
            "Estoque Mínimo",
        ]
        for col_idx, text in enumerate(headers):
            ctk.CTkLabel(
                table_frame,
                text=text,
                font=ctk.CTkFont(weight="bold"),
                text_color="gray",
            ).grid(row=0, column=col_idx, padx=10, pady=10, sticky="w")

        estoque_baixo = metricas.get("estoque_baixo", [])
        if not estoque_baixo:
            ctk.CTkLabel(
                table_frame,
                text="Nenhum item com estoque crítico no momento.",
                text_color="#2ECC71",
            ).grid(row=1, column=0, columnspan=5, padx=10, pady=15, sticky="w")
        else:
            for row_idx, item in enumerate(estoque_baixo, start=1):
                ctk.CTkLabel(table_frame, text=f"#{item[0]}").grid(
                    row=row_idx, column=0, padx=10, pady=6, sticky="w"
                )
                ctk.CTkLabel(table_frame, text=item[1]).grid(
                    row=row_idx, column=1, padx=10, pady=6, sticky="w"
                )
                ctk.CTkLabel(table_frame, text=item[2]).grid(
                    row=row_idx, column=2, padx=10, pady=6, sticky="w"
                )
                ctk.CTkLabel(
                    table_frame,
                    text=f"{item[3]} un.",
                    text_color="#E74C3C",
                    font=ctk.CTkFont(weight="bold"),
                ).grid(row=row_idx, column=3, padx=10, pady=6, sticky="w")
                ctk.CTkLabel(table_frame, text=f"{item[4]} un.").grid(
                    row=row_idx, column=4, padx=10, pady=6, sticky="w"
                )


# ==============================================================================
# VIEW: CONTAS DE CLIENTES & GERAÇÃO DE CARTEIRA
# ==============================================================================
class ContasClientesView(ctk.CTkFrame):

    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.auth = AuthManager()

        self.header_label = ctk.CTkLabel(
            self,
            text="Gestão de Limite de Crédito & Fechamento",
            font=ctk.CTkFont(size=22, weight="bold"),
            anchor="w",
        )
        self.header_label.pack(fill="x", pady=(0, 15))

        filter_frame = ctk.CTkFrame(self, corner_radius=10)
        filter_frame.pack(fill="x", pady=5)

        ctk.CTkLabel(
            filter_frame, text="🏢 Cliente/Oficina:", font=ctk.CTkFont(weight="bold")
        ).pack(side="left", padx=(15, 5), pady=15)

        self.clientes_list = self.auth.get_clientes()
        cli_options = ["Todos os Clientes"] + [
            f"#{c[0]} - {c[1]}" for c in self.clientes_list
        ]

        self.cbo_cliente = ctk.CTkOptionMenu(
            filter_frame,
            values=cli_options,
            width=220,
            command=lambda e: self._filtrar(),
        )
        self.cbo_cliente.pack(side="left", padx=5, pady=15)

        ctk.CTkLabel(
            filter_frame, text="🔍 Pesquisa Rápida:", font=ctk.CTkFont(weight="bold")
        ).pack(side="left", padx=(15, 5), pady=15)
        self.txt_busca = ctk.CTkEntry(
            filter_frame, placeholder_text="Nº Req, veículo ou cliente...", width=200
        )
        self.txt_busca.pack(side="left", padx=5, pady=15)
        self.txt_busca.bind("<KeyRelease>", lambda event: self._filtrar())

        self.btn_quitar_quinzena = ctk.CTkButton(
            filter_frame,
            text="🏦 Quitar Quinzena do Cliente",
            fg_color="#27AE60",
            hover_color="#1E8449",
            command=self._quitar_quinzena,
        )
        self.btn_quitar_quinzena.pack(side="right", padx=15, pady=15)

        self.btn_pdf_extrato = ctk.CTkButton(
            filter_frame,
            text="📄 PDF Extrato",
            fg_color="#34495E",
            hover_color="#2C3E50",
            command=self._gerar_pdf_extrato,
        )
        self.btn_pdf_extrato.pack(side="right", padx=5, pady=15)

        self.clientes_click_frame = ctk.CTkFrame(
            self, corner_radius=10, fg_color="#2C3E50"
        )
        self.clientes_click_frame.pack(fill="x", pady=5)
        ctk.CTkLabel(
            self.clientes_click_frame,
            text="💡 Dica: Clique em um cliente abaixo para selecioná-lo instantaneamente:",
            text_color="#F39C12",
            font=ctk.CTkFont(size=12, weight="bold"),
        ).pack(anchor="w", padx=15, pady=(8, 2))

        self.scroll_cli_botoes = ctk.CTkScrollableFrame(
            self.clientes_click_frame,
            orientation="horizontal",
            height=50,
            fg_color="transparent",
        )
        self.scroll_cli_botoes.pack(fill="x", padx=10, pady=(0, 8))
        self._render_botoes_clientes_rapidos()

        self.summary_frame = ctk.CTkFrame(self, corner_radius=10, fg_color="#D35400")
        self.summary_frame.pack(fill="x", pady=10)

        self.lbl_resumo_pendente = ctk.CTkLabel(
            self.summary_frame,
            text="",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="white",
        )
        self.lbl_resumo_pendente.pack(padx=20, pady=12, anchor="w")

        self.table_container = ctk.CTkScrollableFrame(
            self, corner_radius=10, height=550
        )
        self.table_container.pack(fill="both", expand=True, pady=5)

        self._filtrar()

    def _render_botoes_clientes_rapidos(self):
        for widget in self.scroll_cli_botoes.winfo_children():
            widget.destroy()

        btn_todos = ctk.CTkButton(
            self.scroll_cli_botoes,
            text="🔄 Todos os Clientes",
            fg_color="#34495E",
            hover_color="#2C3E50",
            height=30,
            command=lambda: self._selecionar_cliente_por_clique(
                "Todos os Clientes"
            ),
        )
        btn_todos.pack(side="left", padx=4)

        for c in self.clientes_list:
            cid, cnome = c[0], c[1]
            btn = ctk.CTkButton(
                self.scroll_cli_botoes,
                text=f"#{cid} - {cnome}",
                fg_color="#16A085",
                hover_color="#117A65",
                height=30,
                command=lambda nom=f"#{cid} - {cnome}": (
                    self._selecionar_cliente_por_clique(nom)
                ),
            )
            btn.pack(side="left", padx=4)

    def _selecionar_cliente_por_clique(self, nome_opcao):
        self.cbo_cliente.set(nome_opcao)
        self._filtrar()

    def _obter_cliente_id_selecionado(self):
        sel = self.cbo_cliente.get()
        if sel != "Todos os Clientes" and "#" in sel:
            try:
                return int(sel.split(" - ")[0].replace("#", ""))
            except Exception:
                pass
        return None

    def _filtrar(self):
        cliente_id = self._obter_cliente_id_selecionado()
        termo = self.txt_busca.get().strip()
        reqs = self.auth.get_requisicoes_cliente(cliente_id, termo)
        self._render_tabela(reqs)

        if cliente_id:
            limite, pend, disp, carteira = self.auth.obter_limite_e_saldo(cliente_id)
            texto = ""
            if limite > 0:
                texto += f"LIMITE: R$ {limite:.2f}  |  "
            else:
                texto += "S/ LIMITE APROVADO  |  "
            texto += (
                f"PENDENTE: R$ {pend:.2f}  |  DISPONÍVEL: R$ {disp:.2f}  |  SALDO CARTEIRA: R$ {carteira:.2f}"
            )

            self.summary_frame.configure(
                fg_color="#2C3E50" if limite > 0 else "#E74C3C"
            )
            self.lbl_resumo_pendente.configure(text=texto)
        else:
            total_pendente = sum(r[4] for r in reqs if r[5] == "PENDENTE")
            self.summary_frame.configure(fg_color="#D35400")
            self.lbl_resumo_pendente.configure(
                text=f"TOTAL PENDENTE (TODOS OS CLIENTES): R$ {total_pendente:.2f}"
            )

    def _render_tabela(self, reqs):
        for widget in self.table_container.winfo_children():
            widget.destroy()

        self.table_container.grid_columnconfigure((0, 1, 2, 3, 4, 5, 6), weight=1)
        headers = [
            "Req. Nº",
            "Data / Hora",
            "Cliente",
            "Veículo / Obs",
            "Total (R$)",
            "Status",
            "Ações",
        ]
        for col_idx, text in enumerate(headers):
            ctk.CTkLabel(
                self.table_container,
                text=text,
                font=ctk.CTkFont(weight="bold"),
                text_color="gray",
            ).grid(row=0, column=col_idx, padx=10, pady=10, sticky="w")

        for row_idx, r in enumerate(reqs, start=1):
            req_id, data_v, cli_nome, veic, total, status, vendedor, cid = r

            ctk.CTkLabel(self.table_container, text=f"#{req_id}").grid(
                row=row_idx, column=0, padx=10, pady=6, sticky="w"
            )
            ctk.CTkLabel(self.table_container, text=str(data_v)).grid(
                row=row_idx, column=1, padx=10, pady=6, sticky="w"
            )
            ctk.CTkLabel(self.table_container, text=cli_nome).grid(
                row=row_idx, column=2, padx=10, pady=6, sticky="w"
            )
            ctk.CTkLabel(self.table_container, text=veic if veic else "-").grid(
                row=row_idx, column=3, padx=10, pady=6, sticky="w"
            )
            ctk.CTkLabel(
                self.table_container,
                text=f"R$ {total:.2f}",
                font=ctk.CTkFont(weight="bold"),
            ).grid(row=row_idx, column=4, padx=10, pady=6, sticky="w")

            cor_status = "#E74C3C" if status == "PENDENTE" else "#2ECC71"
            ctk.CTkLabel(
                self.table_container,
                text=status,
                text_color=cor_status,
                font=ctk.CTkFont(weight="bold"),
            ).grid(row=row_idx, column=5, padx=10, pady=6, sticky="w")

            actions_frame = ctk.CTkFrame(
                self.table_container, fg_color="transparent"
            )
            actions_frame.grid(row=row_idx, column=6, padx=5, pady=2, sticky="w")

            ctk.CTkButton(
                actions_frame,
                text="🖨️",
                width=30,
                height=25,
                fg_color="#8E44AD",
                hover_color="#732D91",
                command=lambda rid=req_id: self._reimprimir_req(rid),
            ).pack(side="left", padx=2)

            if status == "PENDENTE":
                ctk.CTkButton(
                    actions_frame,
                    text="💵 Baixar",
                    width=60,
                    height=25,
                    fg_color="#27AE60",
                    hover_color="#1E8449",
                    command=lambda rid=req_id: self._baixar_individual(rid),
                ).pack(side="left", padx=2)

            ctk.CTkButton(
                actions_frame,
                text="❌",
                width=30,
                height=25,
                fg_color="#E74C3C",
                hover_color="#C0392B",
                command=lambda rid=req_id: self._cancelar_venda(rid),
            ).pack(side="left", padx=2)

    def _reimprimir_req(self, req_id):
        itens = self.auth.obter_itens_venda(req_id)
        for r in self.auth.get_requisicoes_cliente():
            if r[0] == req_id:
                cli_info = {"nome": r[2], "cpf": "N/A", "telefone": "N/A", "veiculo": r[3]}
                PDFGenerator.gerar_requisicao(
                    cli_info, itens, r[4], vendedor=r[6], num_req=f"{req_id:04d}"
                )
                break

    def _baixar_individual(self, req_id):
        valor_req = 0.0
        for r in self.auth.get_requisicoes_cliente():
            if r[0] == req_id:
                valor_req = r[4]
                break

        dialog = ctk.CTkInputDialog(
            text=(
                f"Valor da Dívida: R$ {valor_req:.2f}\n\nQuanto o cliente PAGOU AGORA em R$?"
            ),
            title="Baixar e Gerar Carteira",
        )
        valor_str = dialog.get_input()
        if valor_str is None:
            return

        try:
            valor_pago = float(valor_str.replace(",", "."))
        except ValueError:
            messagebox.showerror("Erro", "Valor inválido digitado!")
            return

        sucesso, msg = self.auth.baixar_requisicao(req_id, valor_pago)
        if sucesso:
            messagebox.showinfo("Sucesso", msg)
            self._filtrar()
        else:
            messagebox.showerror("Erro", msg)

    def _quitar_quinzena(self):
        cliente_id = self._obter_cliente_id_selecionado()
        if not cliente_id:
            messagebox.showwarning(
                "Aviso",
                "Selecione um cliente específico no filtro para quitar a quinzena!",
            )
            return

        reqs = self.auth.get_requisicoes_cliente(cliente_id)
        total_pendente = sum(r[4] for r in reqs if r[5] == "PENDENTE")

        if total_pendente <= 0:
            messagebox.showinfo("Informação", "Este cliente não possui pendências.")
            return

        dialog = ctk.CTkInputDialog(
            text=(
                f"Total das Pendências: R$ {total_pendente:.2f}\n\nQuanto o cliente PAGOU AGORA em R$?"
            ),
            title="Quitar Quinzena inteira",
        )
        valor_str = dialog.get_input()
        if valor_str is None:
            return

        try:
            valor_pago = float(valor_str.replace(",", "."))
        except ValueError:
            messagebox.showerror("Erro", "Valor inválido digitado!")
            return

        if messagebox.askyesno(
            "Confirmar",
            "Confirma a quitação de TODAS as pendências deste cliente?",
        ):
            sucesso, msg = self.auth.quitar_todas_requisicoes_cliente(
                cliente_id, valor_pago, total_pendente
            )
            if sucesso:
                messagebox.showinfo("Sucesso", msg)
                self._filtrar()
            else:
                messagebox.showerror("Erro", msg)

    def _gerar_pdf_extrato(self):
        cliente_id = self._obter_cliente_id_selecionado()
        if not cliente_id:
            messagebox.showwarning(
                "Aviso",
                "Selecione um cliente específico para gerar o Extrato Quinzenal!",
            )
            return
        reqs = self.auth.get_requisicoes_cliente(cliente_id)
        pendentes = [r for r in reqs if r[5] == "PENDENTE"]
        if not pendentes:
            messagebox.showinfo(
                "Informação",
                "Este cliente não possui requisições pendentes para esta quinzena.",
            )
            return
        total_acumulado = sum(r[4] for r in pendentes)
        PDFGenerator.gerar_extrato_quinzenal(
            pendentes[0][2], pendentes, total_acumulado
        )

    def _cancelar_venda(self, req_id):
        if messagebox.askyesno(
            "Confirmar Cancelamento",
            f"Deseja CANCELAR a Venda/Requisição #{req_id}?",
        ):
            sucesso, msg = self.auth.cancelar_venda(req_id)
            if sucesso:
                messagebox.showinfo("Sucesso", msg)
                self._filtrar()
            else:
                messagebox.showerror("Erro", msg)


# ==============================================================================
# VIEW: VENDEDORES / EQUIPE
# ==============================================================================
class VendedoresView(ctk.CTkFrame):

    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.auth = AuthManager()
        self.id_user_em_edicao = None
        ctk.CTkLabel(
            self,
            text="Gerenciamento de Equipe / Usuários",
            font=ctk.CTkFont(size=22, weight="bold"),
            anchor="w",
        ).pack(fill="x", pady=(0, 15))

        self.form_frame = ctk.CTkFrame(self, corner_radius=10)
        self.form_frame.pack(fill="x", pady=10)
        self.lbl_title = ctk.CTkLabel(
            self.form_frame,
            text="Cadastrar Novo Usuário / Vendedor",
            font=ctk.CTkFont(size=14, weight="bold"),
        )
        self.lbl_title.pack(anchor="w", padx=15, pady=(10, 5))

        fields_frame = ctk.CTkFrame(self.form_frame, fg_color="transparent")
        fields_frame.pack(fill="x", padx=15, pady=10)
        fields_frame.grid_columnconfigure((0, 1, 2), weight=1)
        self.txt_username = ctk.CTkEntry(
            fields_frame, placeholder_text="Nome de Usuário"
        )
        self.txt_username.grid(row=0, column=0, padx=5, sticky="ew")
        self.txt_password = ctk.CTkEntry(
            fields_frame, placeholder_text="Senha de Acesso", show="*"
        )
        self.txt_password.grid(row=0, column=1, padx=5, sticky="ew")
        self.cbo_role = ctk.CTkOptionMenu(
            fields_frame, values=["Vendedor", "Admin", "Estoquista", "Caixa"]
        )
        self.cbo_role.grid(row=0, column=2, padx=5, sticky="ew")

        btn_actions_frame = ctk.CTkFrame(self.form_frame, fg_color="transparent")
        btn_actions_frame.pack(anchor="e", padx=15, pady=(0, 15))
        self.btn_cancelar = ctk.CTkButton(
            btn_actions_frame,
            text="Cancelar",
            fg_color="gray",
            hover_color="#555555",
            command=self._limpar_formulario,
        )
        self.btn_salvar = ctk.CTkButton(
            btn_actions_frame,
            text="Salvar Usuário",
            fg_color="#2ECC71",
            hover_color="#27AE60",
            command=self._salvar_usuario,
        )
        self.btn_salvar.pack(side="right", padx=5)

        self.lbl_msg = ctk.CTkLabel(
            self.form_frame, text="", font=ctk.CTkFont(size=12, weight="bold")
        )
        self.lbl_msg.pack(pady=5)
        self._render_tabela()

    def _salvar_usuario(self):
        user, pwd, role = (
            self.txt_username.get().strip(),
            self.txt_password.get().strip(),
            self.cbo_role.get(),
        )
        if not user:
            self.lbl_msg.configure(text="Informe o nome!", text_color="#E74C3C")
            return
        if not self.id_user_em_edicao and not pwd:
            self.lbl_msg.configure(text="Informe a senha!", text_color="#E74C3C")
            return
        sucesso, msg = (
            self.auth.update_usuario(
                self.id_user_em_edicao, user, pwd, role
            )
            if self.id_user_em_edicao
            else self.auth.add_usuario(user, pwd, role)
        )
        if sucesso:
            self.lbl_msg.configure(text=msg, text_color="#2ECC71")
            self._limpar_formulario()
            self._render_tabela()
        else:
            self.lbl_msg.configure(text=msg, text_color="#E74C3C")

    def _carregar_para_edicao(self, u):
        self.id_user_em_edicao = u[0]
        self.txt_username.delete(0, "end")
        self.txt_username.insert(0, u[1])
        self.txt_password.delete(0, "end")
        self.cbo_role.set(u[2])
        self.lbl_title.configure(text=f"Editando Usuário #{u[0]}")
        self.btn_salvar.configure(
            text="Salvar Alterações", fg_color="#F39C12", hover_color="#D68910"
        )
        self.btn_cancelar.pack(side="right", padx=5)

    def _limpar_formulario(self):
        self.id_user_em_edicao = None
        self.txt_username.delete(0, "end")
        self.txt_password.delete(0, "end")
        self.lbl_title.configure(text="Cadastrar Novo Usuário / Vendedor")
        self.btn_salvar.configure(
            text="Salvar Usuário", fg_color="#2ECC71", hover_color="#27AE60"
        )
        self.btn_cancelar.pack_forget()

    def _excluir_usuario(self, id_user):
        if self.auth.delete_usuario(id_user)[0]:
            if self.id_user_em_edicao == id_user:
                self._limpar_formulario()
            self._render_tabela()

    def _render_tabela(self):
        if hasattr(self, "table_frame"):
            self.table_frame.destroy()
        self.table_frame = ctk.CTkFrame(self, corner_radius=10)
        self.table_frame.pack(fill="both", expand=True, pady=10)
        self.table_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)
        for col_idx, text in enumerate(
            ["ID", "Nome de Usuário", "Nível de Acesso (Perfil)", "Ações"]
        ):
            ctk.CTkLabel(
                self.table_frame,
                text=text,
                font=ctk.CTkFont(weight="bold"),
                text_color="gray",
            ).grid(row=0, column=col_idx, padx=10, pady=10, sticky="w")
        for row_idx, u in enumerate(self.auth.get_usuarios(), start=1):
            ctk.CTkLabel(self.table_frame, text=f"#{u[0]}").grid(
                row=row_idx, column=0, padx=10, pady=6, sticky="w"
            )
            ctk.CTkLabel(self.table_frame, text=u[1]).grid(
                row=row_idx, column=1, padx=10, pady=6, sticky="w"
            )
            ctk.CTkLabel(
                self.table_frame,
                text=u[2],
                text_color=(
                    "#2ECC71"
                    if u[2] == "Admin"
                    else (
                        "#E67E22"
                        if u[2] == "Estoquista"
                        else ("#F1C40F" if u[2] == "Caixa" else "#3498DB")
                    )
                ),
                font=ctk.CTkFont(weight="bold"),
            ).grid(row=row_idx, column=2, padx=10, pady=6, sticky="w")
            actions_frame = ctk.CTkFrame(self.table_frame, fg_color="transparent")
            actions_frame.grid(row=row_idx, column=3, padx=5, pady=2, sticky="w")
            ctk.CTkButton(
                actions_frame,
                text="✏️",
                width=30,
                height=25,
                fg_color="#F39C12",
                hover_color="#D68910",
                command=lambda usr=u: self._carregar_para_edicao(usr),
            ).pack(side="left", padx=2)
            ctk.CTkButton(
                actions_frame,
                text="🗑️",
                width=30,
                height=25,
                fg_color="#E74C3C",
                hover_color="#C0392B",
                command=lambda id_u=u[0]: self._excluir_usuario(id_u),
            ).pack(side="left", padx=2)


class RelatorioVendasView(ctk.CTkFrame):

    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.auth = AuthManager()
        self.vendas_selecionadas = set()

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        top_bar = ctk.CTkFrame(self, fg_color="transparent")
        top_bar.pack(fill="x", pady=(0, 15))

        ctk.CTkLabel(
            top_bar,
            text="Desempenho e Relatório de Vendas por Vendedor",
            font=ctk.CTkFont(size=22, weight="bold"),
            anchor="w",
        ).pack(side="left")

        self.btn_cancelar_multiplos = ctk.CTkButton(
            top_bar,
            text="🗑️ Cancelar Selecionadas",
            fg_color="#C0392B",
            hover_color="#962D22",
            command=self._cancelar_vendas_selecionadas,
        )
        self.btn_cancelar_multiplos.pack(side="right")

        self.scroll_container = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.scroll_container.pack(fill="both", expand=True)

        self._render_resumo_vendedores()
        self._render_historico_vendas()

    def _render_resumo_vendedores(self):
        ctk.CTkLabel(
            self.scroll_container,
            text="📊 Total de Vendas por Integrante (Expandido)",
            font=ctk.CTkFont(size=16, weight="bold"),
            anchor="w",
        ).pack(fill="x", pady=(10, 5))
        
        cards_frame = ctk.CTkFrame(self.scroll_container, fg_color="transparent")
        cards_frame.pack(fill="x", pady=5)

        dados = self.auth.get_vendas_por_vendedor()
        if not dados:
            ctk.CTkLabel(
                cards_frame, text="Nenhuma venda registrada.", text_color="gray"
            ).pack(anchor="w", padx=10, pady=10)
            return

        for row in dados:
            card = ctk.CTkFrame(cards_frame, corner_radius=10, fg_color="#2C3E50")
            card.pack(fill="x", pady=5)
            
            # Ajuste de layout interno do card para ocupar toda a largura sem esticar de forma errada
            card.grid_columnconfigure(0, weight=1)
            
            info_frame = ctk.CTkFrame(card, fg_color="transparent")
            info_frame.pack(fill="x", padx=15, pady=10)

            ctk.CTkLabel(
                info_frame,
                text=f"👤 {row[0].upper()}",
                font=ctk.CTkFont(size=15, weight="bold"),
                text_color="#3498DB",
            ).pack(side="left")
            ctk.CTkLabel(
                info_frame,
                text=(
                    f"Faturamento: R$ {row[2] or 0.0:.2f}  |  Pedidos Fechados: {row[1]}"
                ),
                font=ctk.CTkFont(size=13, weight="bold"),
                text_color="#2ECC71",
            ).pack(side="right")

    def _render_historico_vendas(self):
        if hasattr(self, "table_history_container"):
            self.table_history_container.destroy()

        ctk.CTkLabel(
            self.scroll_container,
            text="📋 Histórico Detalhado de Vendas (Seleção Múltipla)",
            font=ctk.CTkFont(size=16, weight="bold"),
            anchor="w",
        ).pack(fill="x", pady=(20, 5))

        # Mudança aqui: Trocamos o CTkScrollableFrame com altura fixa por um CTkFrame comum para usar o scroll global da página
        self.table_history_container = ctk.CTkFrame(
            self.scroll_container, corner_radius=10, fg_color="transparent"
        )
        self.table_history_container.pack(fill="both", expand=True, pady=5)
        
        for i in range(8):
            self.table_history_container.grid_columnconfigure(i, weight=2 if i in [2, 3] else 1)

        headers = [
            "Sel.",
            "Cód. Venda",
            "Data / Hora",
            "Cliente",
            "Vendedor",
            "Pagamento",
            "Total (R$)",
            "Ação Individual",
        ]
        for col_idx, text in enumerate(headers):
            ctk.CTkLabel(
                self.table_history_container,
                text=text,
                font=ctk.CTkFont(weight="bold"),
                text_color="gray",
            ).grid(row=0, column=col_idx, padx=8, pady=10, sticky="w")

        vendas = self.auth.get_historico_vendas()
        if not vendas:
            ctk.CTkLabel(
                self.table_history_container,
                text="Nenhuma venda registrada no histórico.",
                text_color="gray",
            ).grid(row=1, column=0, columnspan=8, padx=8, pady=15, sticky="w")
            return

        for row_idx, v in enumerate(vendas, start=1):
            vid = v[0]

            var_chk = ctk.BooleanVar(value=(vid in self.vendas_selecionadas))
            chk = ctk.CTkCheckBox(
                self.table_history_container,
                text="",
                width=20,
                variable=var_chk,
                command=lambda id_v=vid, var=var_chk: self._toggle_selecao_venda(
                    id_v, var
                ),
            )
            chk.grid(row=row_idx, column=0, padx=8, pady=6, sticky="w")

            ctk.CTkLabel(self.table_history_container, text=f"#{vid}").grid(
                row=row_idx, column=1, padx=8, pady=6, sticky="w"
            )
            ctk.CTkLabel(self.table_history_container, text=str(v[1])).grid(
                row=row_idx, column=2, padx=8, pady=6, sticky="w"
            )
            ctk.CTkLabel(self.table_history_container, text=v[2]).grid(
                row=row_idx, column=3, padx=8, pady=6, sticky="w"
            )
            ctk.CTkLabel(
                self.table_history_container,
                text=v[3],
                font=ctk.CTkFont(weight="bold"),
                text_color="#E67E22",
            ).grid(row=row_idx, column=4, padx=8, pady=6, sticky="w")
            ctk.CTkLabel(self.table_history_container, text=v[4]).grid(
                row=row_idx, column=5, padx=8, pady=6, sticky="w"
            )
            ctk.CTkLabel(
                self.table_history_container,
                text=f"R$ {v[5]:.2f}",
                font=ctk.CTkFont(weight="bold"),
                text_color="#2ECC71",
            ).grid(row=row_idx, column=6, padx=8, pady=6, sticky="w")

            ctk.CTkButton(
                self.table_history_container,
                text="❌ Cancelar",
                width=70,
                height=25,
                fg_color="#E74C3C",
                hover_color="#C0392B",
                command=lambda id_v=vid: self._cancelar_venda(id_v),
            ).grid(row=row_idx, column=7, padx=8, pady=6, sticky="w")

    def _toggle_selecao_venda(self, venda_id, var):
        if var.get():
            self.vendas_selecionadas.add(venda_id)
        else:
            self.vendas_selecionadas.discard(venda_id)

    def _cancelar_venda(self, venda_id):
        if messagebox.askyesno("Confirmar", f"Cancelar a venda #{venda_id}?"):
            if self.auth.cancelar_venda(venda_id)[0]:
                self.vendas_selecionadas.discard(venda_id)
                self._render_resumo_vendedores()
                self._render_historico_vendas()

    def _cancelar_vendas_selecionadas(self):
        if not self.vendas_selecionadas:
            messagebox.showwarning(
                "Aviso", "Nenhuma venda foi selecionada para cancelamento múltiplo."
            )
            return

        total_sel = len(self.vendas_selecionadas)
        if messagebox.askyesno(
            "Confirmar Cancelamento Múltiplo",
            f"Deseja realmente CANCELAR as {total_sel} vendas selecionadas?",
        ):
            sucessos = 0
            for vid in list(self.vendas_selecionadas):
                res, _ = self.auth.cancelar_venda(vid)
                if res:
                    self.vendas_selecionadas.discard(vid)
                    sucessos += 1

            messagebox.showinfo(
                "Concluído", f"{sucessos} vendas canceladas com sucesso."
            )
            self._render_resumo_vendedores()
            self._render_historico_vendas()


class FornecedoresView(ctk.CTkFrame):

    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.auth = AuthManager()
        self.id_forn_em_edicao = None
        ctk.CTkLabel(
            self,
            text="Cadastro e Gestão de Fornecedores",
            font=ctk.CTkFont(size=22, weight="bold"),
            anchor="w",
        ).pack(fill="x", pady=(0, 15))
        self.form_frame = ctk.CTkFrame(self, corner_radius=10)
        self.form_frame.pack(fill="x", pady=10)
        self.lbl_title = ctk.CTkLabel(
            self.form_frame,
            text="Cadastrar Novo Fornecedor",
            font=ctk.CTkFont(size=14, weight="bold"),
        )
        self.lbl_title.pack(anchor="w", padx=15, pady=(10, 5))
        fields_frame = ctk.CTkFrame(self.form_frame, fg_color="transparent")
        fields_frame.pack(fill="x", padx=15, pady=10)
        fields_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)
        self.txt_nome = ctk.CTkEntry(fields_frame, placeholder_text="Razão Social")
        self.txt_nome.grid(row=0, column=0, padx=5, sticky="ew")
        self.txt_vendedor = ctk.CTkEntry(fields_frame, placeholder_text="Vendedor")
        self.txt_vendedor.grid(row=0, column=1, padx=5, sticky="ew")
        self.txt_tel = ctk.CTkEntry(fields_frame, placeholder_text="Telefone")
        self.txt_tel.grid(row=0, column=2, padx=5, sticky="ew")
        self.txt_email = ctk.CTkEntry(fields_frame, placeholder_text="E-mail")
        self.txt_email.grid(row=0, column=3, padx=5, sticky="ew")
        btn_actions_frame = ctk.CTkFrame(self.form_frame, fg_color="transparent")
        btn_actions_frame.pack(anchor="e", padx=15, pady=(0, 15))
        self.btn_cancelar = ctk.CTkButton(
            btn_actions_frame,
            text="Cancelar",
            fg_color="gray",
            hover_color="#555555",
            command=self._limpar_formulario,
        )
        self.btn_salvar = ctk.CTkButton(
            btn_actions_frame,
            text="Salvar Fornecedor",
            fg_color="#3498DB",
            hover_color="#2980B9",
            command=self._salvar_fornecedor,
        )
        self.btn_salvar.pack(side="right", padx=5)
        self.lbl_msg = ctk.CTkLabel(
            self.form_frame, text="", font=ctk.CTkFont(size=12, weight="bold")
        )
        self.lbl_msg.pack(pady=5)
        self.search_frame = ctk.CTkFrame(self, corner_radius=10)
        self.search_frame.pack(fill="x", pady=(10, 5))
        self.txt_busca = ctk.CTkEntry(
            self.search_frame, placeholder_text="🔍 Pesquisa...", height=35
        )
        self.txt_busca.pack(
            side="left", fill="x", expand=True, padx=(15, 5), pady=10
        )
        self.txt_busca.bind(
            "<KeyRelease>", lambda event: self._filtrar_tabela()
        )
        self._render_tabela()

    def _filtrar_tabela(self):
        self._render_tabela(
            fornecedores=(
                self.auth.search_fornecedores(self.txt_busca.get().strip())
                if self.txt_busca.get().strip()
                else None
            )
        )

    def _salvar_fornecedor(self):
        if not self.txt_nome.get():
            self.lbl_msg.configure(text="Nome obrigatório!", text_color="#E74C3C")
            return
        sucesso, msg = (
            self.auth.update_fornecedor(
                self.id_forn_em_edicao,
                self.txt_nome.get(),
                self.txt_vendedor.get(),
                self.txt_tel.get(),
                self.txt_email.get(),
            )
            if self.id_forn_em_edicao
            else self.auth.add_fornecedor(
                self.txt_nome.get(),
                self.txt_vendedor.get(),
                self.txt_tel.get(),
                self.txt_email.get(),
            )
        )
        if sucesso:
            self.lbl_msg.configure(text=msg, text_color="#2ECC71")
            self._limpar_formulario()
            self._render_tabela()

    def _carregar_para_edicao(self, f):
        self.id_forn_em_edicao = f[0]
        self.txt_nome.delete(0, "end")
        self.txt_nome.insert(0, f[1] if f[1] else "")
        self.txt_vendedor.delete(0, "end")
        self.txt_vendedor.insert(0, f[2] if f[2] else "")
        self.txt_tel.delete(0, "end")
        self.txt_tel.insert(0, f[3] if f[3] else "")
        self.txt_email.delete(0, "end")
        self.txt_email.insert(0, f[4] if f[4] else "")
        self.lbl_title.configure(text=f"Editando Fornecedor #{f[0]}")
        self.btn_salvar.configure(
            text="Salvar Alterações", fg_color="#F39C12", hover_color="#D68910"
        )
        self.btn_cancelar.pack(side="right", padx=5)

    def _excluir_fornecedor(self, id_f):
        if self.auth.delete_fornecedor(id_f)[0]:
            self._render_tabela()

    def _limpar_formulario(self):
        self.id_forn_em_edicao = None
        self.txt_nome.delete(0, "end")
        self.txt_vendedor.delete(0, "end")
        self.txt_tel.delete(0, "end")
        self.txt_email.delete(0, "end")
        self.lbl_title.configure(text="Cadastrar Novo Fornecedor")
        self.btn_salvar.configure(
            text="Salvar Fornecedor", fg_color="#3498DB", hover_color="#2980B9"
        )
        self.btn_cancelar.pack_forget()

    def _render_tabela(self, fornecedores=None):
        if hasattr(self, "table_frame"):
            self.table_frame.destroy()
        self.table_frame = ctk.CTkFrame(self, corner_radius=10)
        self.table_frame.pack(fill="both", expand=True, pady=10)
        self.table_frame.grid_columnconfigure((0, 1, 2, 3, 4), weight=1)
        for col_idx, text in enumerate(
            ["ID", "Nome / Razão Social", "VENDEDOR", "Telefone", "Ações"]
        ):
            ctk.CTkLabel(
                self.table_frame,
                text=text,
                font=ctk.CTkFont(weight="bold"),
                text_color="gray",
            ).grid(row=0, column=col_idx, padx=10, pady=10, sticky="w")
        for row_idx, f in enumerate(
            fornecedores or self.auth.get_fornecedores(), start=1
        ):
            ctk.CTkLabel(self.table_frame, text=f"#{f[0]}").grid(
                row=row_idx, column=0, padx=10, pady=6, sticky="w"
            )
            ctk.CTkLabel(self.table_frame, text=f[1]).grid(
                row=row_idx, column=1, padx=10, pady=6, sticky="w"
            )
            ctk.CTkLabel(self.table_frame, text=f[2] if f[2] else "-").grid(
                row=row_idx, column=2, padx=10, pady=6, sticky="w"
            )
            ctk.CTkLabel(self.table_frame, text=f[3] if f[3] else "-").grid(
                row=row_idx, column=3, padx=10, pady=6, sticky="w"
            )
            actions_frame = ctk.CTkFrame(self.table_frame, fg_color="transparent")
            actions_frame.grid(row=row_idx, column=4, padx=5, pady=2, sticky="w")
            ctk.CTkButton(
                actions_frame,
                text="✏️",
                width=30,
                height=25,
                fg_color="#F39C12",
                hover_color="#D68910",
                command=lambda forn=f: self._carregar_para_edicao(forn),
            ).pack(side="left", padx=2)
            ctk.CTkButton(
                actions_frame,
                text="🗑️",
                width=30,
                height=25,
                fg_color="#E74C3C",
                hover_color="#C0392B",
                command=lambda id_f=f[0]: self._excluir_fornecedor(id_f),
            ).pack(side="left", padx=2)


# ==============================================================================
# VIEW: PECAS (COM CARREGAMENTO RÁPIDO EM SEGUNDO PLANO E BUSCA OTIMIZADA)
# ==============================================================================
class PecasView(ctk.CTkFrame):

    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.auth = AuthManager()
        self.id_peca_em_edicao = None
        self._timer_busca = None

        ctk.CTkLabel(
            self,
            text="Gerenciamento de Peças e Estoque",
            font=ctk.CTkFont(size=22, weight="bold"),
            anchor="w",
        ).pack(fill="x", pady=(0, 15))
        
        self.form_frame = ctk.CTkFrame(self, corner_radius=10)
        self.form_frame.pack(fill="x", pady=10)
        
        self.lbl_title = ctk.CTkLabel(
            self.form_frame,
            text="Cadastrar Nova Peça",
            font=ctk.CTkFont(size=14, weight="bold"),
        )
        self.lbl_title.pack(anchor="w", padx=15, pady=(10, 5))
        
        fields_frame1 = ctk.CTkFrame(self.form_frame, fg_color="transparent")
        fields_frame1.pack(fill="x", padx=15, pady=5)
        fields_frame1.grid_columnconfigure((0, 1, 2, 3, 4, 5, 6), weight=1)
        
        self.txt_codigo = ctk.CTkEntry(fields_frame1, placeholder_text="Cód. Peça *")
        self.txt_codigo.grid(row=0, column=0, padx=3, sticky="ew")
        
        self.txt_nome = ctk.CTkEntry(fields_frame1, placeholder_text="Descrição *")
        self.txt_nome.grid(row=0, column=1, padx=3, sticky="ew")
        
        self.txt_aplicacao = ctk.CTkEntry(fields_frame1, placeholder_text="Aplicação")
        self.txt_aplicacao.grid(row=0, column=2, padx=3, sticky="ew")
        
        self.txt_loc = ctk.CTkEntry(fields_frame1, placeholder_text="Loc.")
        self.txt_loc.grid(row=0, column=3, padx=3, sticky="ew")
        
        self.txt_preco_custo = ctk.CTkEntry(fields_frame1, placeholder_text="P. Custo (R$)")
        self.txt_preco_custo.grid(row=0, column=4, padx=3, sticky="ew")
        
        self.txt_preco = ctk.CTkEntry(fields_frame1, placeholder_text="P. Venda (R$) *")
        self.txt_preco.grid(row=0, column=5, padx=3, sticky="ew")
        
        self.txt_estoque = ctk.CTkEntry(fields_frame1, placeholder_text="Qtd Estoque *")
        self.txt_estoque.grid(row=0, column=6, padx=3, sticky="ew")

        fields_frame2 = ctk.CTkFrame(self.form_frame, fg_color="transparent")
        fields_frame2.pack(fill="x", padx=15, pady=5)
        fields_frame2.grid_columnconfigure(0, weight=1)

        self.txt_codigos_alternativos = ctk.CTkEntry(
            fields_frame2, 
            placeholder_text="Códigos Alternativos / Equivalentes separados por vírgula (Ex: 030103, COD9988)"
        )
        self.txt_codigos_alternativos.grid(row=0, column=0, sticky="ew", padx=3)

        chk_frame = ctk.CTkFrame(self.form_frame, fg_color="transparent")
        chk_frame.pack(anchor="w", padx=15, pady=(0, 5))
        self.chk_permite_desconto = ctk.CTkCheckBox(
            chk_frame,
            text="Permitir desconto automático neste item nas vendas",
            font=ctk.CTkFont(size=12, weight="bold"),
        )
        self.chk_permite_desconto.pack(side="left")
        self.chk_permite_desconto.select()

        info_bar_frame = ctk.CTkFrame(self.form_frame, fg_color="transparent")
        info_bar_frame.pack(fill="x", padx=15, pady=(5, 10))
        self.lbl_resumo_pecas = ctk.CTkLabel(
            info_bar_frame,
            text="📦 Total: 0",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#3498DB",
        )
        self.lbl_resumo_pecas.pack(side="left", padx=5)
        self.lbl_resumo_valor = ctk.CTkLabel(
            info_bar_frame,
            text="💰 Valor: R$ 0,00",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#2ECC71",
        )
        self.lbl_resumo_valor.pack(side="left", padx=20)
        
        btn_actions_frame = ctk.CTkFrame(self.form_frame, fg_color="transparent")
        btn_actions_frame.pack(anchor="e", padx=15, pady=(0, 15))
        self.btn_cancelar = ctk.CTkButton(
            btn_actions_frame,
            text="Cancelar",
            fg_color="gray",
            hover_color="#555555",
            command=self._limpar_formulario,
        )
        self.btn_salvar = ctk.CTkButton(
            btn_actions_frame,
            text="Cadastrar Peça",
            fg_color="#2ECC71",
            hover_color="#27AE60",
            command=self._salvar_peca,
        )
        self.btn_salvar.pack(side="right", padx=5)
        
        self.lbl_msg = ctk.CTkLabel(
            self.form_frame, text="", font=ctk.CTkFont(size=12, weight="bold")
        )
        self.lbl_msg.pack(pady=5)
        
        self.search_frame = ctk.CTkFrame(self, corner_radius=10)
        self.search_frame.pack(fill="x", pady=(10, 5))
        self.txt_busca = ctk.CTkEntry(
            self.search_frame, placeholder_text="🔍 Digite para pesquisar código, equivalentes, descrição...", height=35
        )
        self.txt_busca.pack(
            side="left", fill="x", expand=True, padx=(15, 5), pady=10
        )

        self.txt_busca.bind("<KeyRelease>", self._disparar_busca_com_debounce)
        
        # Carregamento em segundo plano para não travar a abertura da tela
        threading.Thread(target=self._carregar_dados_iniciais, daemon=True).start()

    def _carregar_dados_iniciais(self):
        try:
            todas_pecas = self.auth.get_pecas()
            pecas_iniciais = todas_pecas[:100]
            self.after(0, lambda: self._render_tabela(pecas=pecas_iniciais))
        except Exception:
            pass

    def _disparar_busca_com_debounce(self, event=None):
        if self._timer_busca is not None:
            self._timer_busca.cancel()
        self._timer_busca = threading.Timer(0.3, self._executar_busca_efetiva)
        self._timer_busca.start()

    def _executar_busca_efetiva(self):
        termo = self.txt_busca.get().strip()
        if len(termo) >= 2:
            pecas = self.auth.search_pecas(termo)
        elif not termo:
            pecas = self.auth.get_pecas()[:100]
        else:
            return
        self.after(0, lambda: self._render_tabela(pecas=pecas))

    def _atualizar_cards_resumo(self):
        try:
            r = self.auth.get_resumo_estoque()
            self.lbl_resumo_pecas.configure(
                text=f"📦 Cadastrados: {r.get('total_itens', 0)} ({r.get('total_unidades', 0)} un.)"
            )
            self.lbl_resumo_valor.configure(
                text=f"💰 Valor: R$ {r.get('valor_total', 0.0):,.2f}".replace(",", "v").replace(".", ",").replace("v", ".")
            )
        except:
            pass

    def _salvar_peca(self):
        c = self.txt_codigo.get().strip()
        n = self.txt_nome.get().strip()
        a = self.txt_aplicacao.get().strip()
        l = self.txt_loc.get().strip() or "N/A"
        pr = self.txt_preco.get().strip()
        es = self.txt_estoque.get().strip()
        cod_alt = self.txt_codigos_alternativos.get().strip()
        permite_desc = True if self.chk_permite_desconto.get() == 1 else False

        if not c or not n or not pr or not es:
            self.lbl_msg.configure(text="Preencha os campos obrigatórios (*)", text_color="#E74C3C")
            return
        try:
            p_custo_val = float((self.txt_preco_custo.get().strip() or "0").replace(",", "."))
            p_venda_val = float(pr.replace(",", "."))
            est_val = int(es)

            if self.id_peca_em_edicao is not None:
                sucesso, msg = self.auth.update_peca(
                    peca_id=self.id_peca_em_edicao,
                    codigo=c,
                    descricao=n,
                    aplicacao=a,
                    preco=p_venda_val,
                    estoque=est_val,
                    localizacao=l,
                    preco_custo=p_custo_val,
                    permite_desconto=permite_desc,
                    codigos_alternativos=cod_alt
                )
            else:
                sucesso, msg = self.auth.add_peca(
                    codigo=c,
                    descricao=n,
                    aplicacao=a,
                    preco=p_venda_val,
                    estoque=est_val,
                    estoque_minimo=2,
                    localizacao=l,
                    preco_custo=p_custo_val,
                    permite_desconto=permite_desc,
                    codigos_alternativos=cod_alt
                )

            if sucesso:
                self.lbl_msg.configure(text=msg, text_color="#2ECC71")
                self._limpar_formulario()
                self._render_tabela()
            else:
                self.lbl_msg.configure(text=msg, text_color="#E74C3C")
        except ValueError:
            self.lbl_msg.configure(text="Valores numéricos inválidos!", text_color="#E74C3C")

    def _carregar_para_edicao(self, p):
        self.id_peca_em_edicao = p[0]
        self.txt_codigo.delete(0, "end")
        self.txt_codigo.insert(0, p[1])
        desc, app = (
            (p[2].rsplit(" (", 1)[0], p[2].rsplit(" (", 1)[1].replace(")", ""))
            if "(" in p[2] and p[2].endswith(")")
            else (p[2], p[3] if p[3] else "")
        )
        self.txt_nome.delete(0, "end")
        self.txt_nome.insert(0, desc)
        self.txt_aplicacao.delete(0, "end")
        self.txt_aplicacao.insert(0, app)
        self.txt_loc.delete(0, "end")
        self.txt_loc.insert(0, p[7] if len(p) > 7 and p[7] else "N/A")
        self.txt_preco_custo.delete(0, "end")
        self.txt_preco_custo.insert(0, f"{p[8] if len(p) > 8 and p[8] else 0.0:.2f}")
        self.txt_preco.delete(0, "end")
        self.txt_preco.insert(0, f"{p[4]:.2f}")
        self.txt_estoque.delete(0, "end")
        self.txt_estoque.insert(0, str(p[5]))

        cod_alt_val = p[10] if len(p) > 10 and p[10] is not None else ""
        self.txt_codigos_alternativos.delete(0, "end")
        self.txt_codigos_alternativos.insert(0, cod_alt_val)

        permite = p[9] if len(p) > 9 and p[9] is not None else True
        if permite:
            self.chk_permite_desconto.select()
        else:
            self.chk_permite_desconto.deselect()

        self.lbl_title.configure(text=f"Editando Peça #{p[0]}")
        self.btn_salvar.configure(text="Salvar", fg_color="#F39C12", hover_color="#D68910")
        self.btn_cancelar.pack(side="right", padx=5)

    def _excluir_peca(self, id_peca):
        if self.auth.delete_peca(id_peca)[0]:
            self._render_tabela()

    def _limpar_formulario(self):
        self.id_peca_em_edicao = None
        self.txt_codigo.delete(0, "end")
        self.txt_nome.delete(0, "end")
        self.txt_aplicacao.delete(0, "end")
        self.txt_loc.delete(0, "end")
        self.txt_preco_custo.delete(0, "end")
        self.txt_preco.delete(0, "end")
        self.txt_estoque.delete(0, "end")
        self.txt_codigos_alternativos.delete(0, "end")
        self.chk_permite_desconto.select()
        self.lbl_title.configure(text="Cadastrar Nova Peça")
        self.btn_salvar.configure(text="Cadastrar Peça", fg_color="#2ECC71", hover_color="#27AE60")
        self.btn_cancelar.pack_forget()

    def _render_tabela(self, pecas=None):
        if hasattr(self, "table_frame"):
            self.table_frame.destroy()
        self.table_frame = ctk.CTkFrame(self, corner_radius=10)
        self.table_frame.pack(fill="both", expand=True, pady=10)
        
        for i in range(9):
            self.table_frame.grid_columnconfigure(i, weight=2 if i == 2 else 1)

        headers = [
            "Código",
            "Descrição",
            "Aplicação",
            "Loc",
            "P. Custo",
            "P. Venda",
            "Estoque",
            "Auto.",
            "Ações",
        ]
        for col_idx, text in enumerate(headers):
            ctk.CTkLabel(
                self.table_frame,
                text=text,
                font=ctk.CTkFont(weight="bold"),
                text_color="gray",
            ).grid(row=0, column=col_idx, padx=4, pady=10, sticky="w")

        lista_pecas = pecas if pecas is not None else self.auth.get_pecas()[:100]

        for row_idx, p in enumerate(lista_pecas, start=1):
            desc, app = (
                (p[2].rsplit(" (", 1)[0], p[2].rsplit(" (", 1)[1].replace(")", ""))
                if "(" in p[2] and p[2].endswith(")")
                else (p[2], p[3] if p[3] else "-")
            )
            permite = p[9] if len(p) > 9 and p[9] is not None else True

            ctk.CTkLabel(self.table_frame, text=p[1], font=ctk.CTkFont(weight="bold")).grid(
                row=row_idx, column=0, padx=4, pady=6, sticky="w"
            )
            ctk.CTkLabel(self.table_frame, text=desc).grid(
                row=row_idx, column=1, padx=4, pady=6, sticky="w"
            )
            ctk.CTkLabel(self.table_frame, text=app).grid(
                row=row_idx, column=2, padx=4, pady=6, sticky="w"
            )
            ctk.CTkLabel(
                self.table_frame,
                text=p[7] if len(p) > 7 and p[7] else "N/A",
                font=ctk.CTkFont(weight="bold"),
                text_color="#F39C12",
            ).grid(row=row_idx, column=3, padx=4, pady=6, sticky="w")
            ctk.CTkLabel(
                self.table_frame,
                text=f"R$ {p[8] if len(p) > 8 and p[8] else 0.0:.2f}",
                text_color="gray",
            ).grid(row=row_idx, column=4, padx=4, pady=6, sticky="w")
            ctk.CTkLabel(
                self.table_frame,
                text=f"R$ {p[4]:.2f}",
                font=ctk.CTkFont(weight="bold"),
            ).grid(row=row_idx, column=5, padx=4, pady=6, sticky="w")
            ctk.CTkLabel(
                self.table_frame,
                text=f"{p[5]} un.",
                text_color=(
                    "#2ECC71" if p[5] > 5 else ("#E67E22" if p[5] > 0 else "#E74C3C")
                ),
            ).grid(row=row_idx, column=6, padx=4, pady=6, sticky="w")
            ctk.CTkLabel(
                self.table_frame,
                text="Sim" if permite else "Não",
                text_color="#2ECC71" if permite else "#E74C3C",
                font=ctk.CTkFont(weight="bold"),
            ).grid(row=row_idx, column=7, padx=4, pady=6, sticky="w")

            actions_frame = ctk.CTkFrame(self.table_frame, fg_color="transparent")
            actions_frame.grid(row=row_idx, column=8, padx=2, pady=2, sticky="w")
            ctk.CTkButton(
                actions_frame,
                text="✏️",
                width=26,
                height=25,
                fg_color="#F39C12",
                hover_color="#D68910",
                command=lambda peca=p: self._carregar_para_edicao(peca),
            ).pack(side="left", padx=1)
            ctk.CTkButton(
                actions_frame,
                text="🗑️",
                width=26,
                height=25,
                fg_color="#E74C3C",
                hover_color="#C0392B",
                command=lambda id_peca=p[0]: self._excluir_peca(id_peca),
            ).pack(side="left", padx=1)
        
        self._atualizar_cards_resumo()


class MovimentacaoView(ctk.CTkFrame):

    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.auth = AuthManager()
        
        top_header_frame = ctk.CTkFrame(self, fg_color="transparent")
        top_header_frame.pack(fill="x", pady=(0, 15))

        ctk.CTkLabel(
            top_header_frame,
            text="Entrada e Saída de Estoque",
            font=ctk.CTkFont(size=22, weight="bold"),
            anchor="w",
        ).pack(side="left")

        self.btn_importar_xml = ctk.CTkButton(
            top_header_frame,
            text="📥 Importar XML NF-e",
            fg_color="#2980B9",
            hover_color="#1F6AA5",
            width=160,
            command=self._importar_xml_nota,
        )
        self.btn_importar_xml.pack(side="right")

        self.form_frame = ctk.CTkFrame(self, corner_radius=10)
        self.form_frame.pack(fill="x", pady=10)
        ctk.CTkLabel(
            self.form_frame,
            text="Lançar Movimentação Manual",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).pack(anchor="w", padx=15, pady=(10, 5))
        search_peca_frame = ctk.CTkFrame(self.form_frame, fg_color="transparent")
        search_peca_frame.pack(fill="x", padx=15, pady=(0, 5))
        self.txt_busca_peca = ctk.CTkEntry(
            search_peca_frame, placeholder_text="🔍 Filtrar peça...", height=35
        )
        self.txt_busca_peca.pack(fill="x", expand=True)
        self.txt_busca_peca.bind(
            "<KeyRelease>", lambda event: self._filtrar_opcoes_pecas()
        )
        fields_frame = ctk.CTkFrame(self.form_frame, fg_color="transparent")
        fields_frame.pack(fill="x", padx=15, pady=10)
        fields_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)
        self.pecas_filtradas = self.auth.get_pecas()
        peca_options = [
            f"#{p[0]} - {p[1]} ({p[2]})" for p in self.pecas_filtradas
        ] or ["Nenhuma peça"]
        self.cbo_peca = ctk.CTkOptionMenu(
            fields_frame, values=peca_options, height=35
        )
        self.cbo_peca.grid(row=0, column=0, padx=5, sticky="ew")
        if peca_options:
            self.cbo_peca.set(peca_options[0])
        self.cbo_tipo = ctk.CTkOptionMenu(
            fields_frame, values=["ENTRADA", "SAIDA"], height=35
        )
        self.cbo_tipo.grid(row=0, column=1, padx=5, sticky="ew")
        self.txt_qtd = ctk.CTkEntry(fields_frame, placeholder_text="Qtd", height=35)
        self.txt_qtd.grid(row=0, column=2, padx=5, sticky="ew")
        self.txt_motivo = ctk.CTkEntry(
            fields_frame, placeholder_text="Motivo", height=35
        )
        self.txt_motivo.grid(row=0, column=3, padx=5, sticky="ew")
        ctk.CTkButton(
            self.form_frame,
            text="Confirmar Movimentação",
            fg_color="#27AE60",
            hover_color="#1E8449",
            height=35,
            command=self._confirmar_movimentacao,
        ).pack(anchor="e", padx=15, pady=(0, 15))
        self.lbl_msg = ctk.CTkLabel(
            self.form_frame, text="", font=ctk.CTkFont(size=12, weight="bold")
        )
        self.lbl_msg.pack(pady=5)
        self.hist_header_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.hist_header_frame.pack(fill="x", pady=(15, 0))
        ctk.CTkLabel(
            self.hist_header_frame,
            text="Histórico de Movimentações",
            font=ctk.CTkFont(size=16, weight="bold"),
            anchor="w",
        ).pack(side="left")
        ctk.CTkButton(
            self.hist_header_frame,
            text="🗑️ Limpar",
            fg_color="#E74C3C",
            hover_color="#C0392B",
            width=140,
            command=self._limpar_historico,
        ).pack(side="right")
        self._render_historico()

    def _importar_xml_nota(self):
        arquivo_xml = filedialog.askopenfilename(
            title="Selecionar XML da Nota Fiscal",
            filetypes=[("Arquivos XML", "*.xml"), ("Todos os arquivos", "*.*")],
        )
        if not arquivo_xml:
            return

        sucesso, resultado = XMLParser.ler_xml_nota_fiscal(arquivo_xml)
        if not sucesso:
            messagebox.showerror("Erro de Leitura", resultado)
            return

        num_n = resultado["numero_nota"]
        forn = resultado["nome_fornecedor"]
        total_itens = len(resultado["itens"])

        if messagebox.askyesno(
            "Confirmar Importação",
            f"Nota Fiscal nº: {num_n}\nFornecedor: {forn}\nTotal de produtos: {total_itens} itens\n\nDeseja confirmar a entrada automática no estoque?",
        ):
            ok, msg = self.auth.importar_entrada_xml(resultado)
            if ok:
                messagebox.showinfo("Sucesso", msg)
                self._render_historico()
            else:
                messagebox.showerror("Erro", msg)

    def _filtrar_opcoes_pecas(self):
        termo = self.txt_busca_peca.get().strip()
        self.pecas_filtradas = (
            self.auth.search_pecas(termo) if termo else self.auth.get_pecas()
        )
        opcoes = [
            f"#{p[0]} - {p[1]} ({p[2]})" for p in self.pecas_filtradas
        ] or ["Nenhuma peça"]
        self.cbo_peca.configure(values=opcoes)
        if opcoes:
            self.cbo_peca.set(opcoes[0])

    def _confirmar_movimentacao(self):
        if not self.pecas_filtradas or self.cbo_peca.get() == "Nenhuma peça":
            return
        tipo, qtd_str, motivo = (
            self.cbo_tipo.get(),
            self.txt_qtd.get(),
            self.txt_motivo.get(),
        )
        if not qtd_str.isdigit() or int(qtd_str) <= 0:
            self.lbl_msg.configure(text="Qtd inválida!", text_color="#E74C3C")
            return
        sucesso, msg = self.auth.registrar_movimentacao(
            int(self.cbo_peca.get().split(" - ")[0].replace("#", "")),
            tipo,
            int(qtd_str),
            motivo,
        )
        if sucesso:
            self.lbl_msg.configure(text=msg, text_color="#2ECC71")
            self.txt_qtd.delete(0, "end")
            self.txt_motivo.delete(0, "end")
            self._render_historico()
        else:
            self.lbl_msg.configure(text=msg, text_color="#E74C3C")

    def _limpar_historico(self):
        if (
            messagebox.askyesno("Confirmar", "Apagar histórico?")
            and self.auth.limpar_historico_movimentacoes()[0]
        ):
            self._render_historico()

    def _render_historico(self):
        if hasattr(self, "table_frame"):
            self.table_frame.destroy()
        self.table_frame = ctk.CTkFrame(self, corner_radius=10)
        self.table_frame.pack(fill="both", expand=True, pady=10)
        self.table_frame.grid_columnconfigure((0, 1, 2, 3, 4, 5), weight=1)
        for col_idx, text in enumerate(
            ["Cód", "Desc", "Tipo", "Qtd", "Motivo", "Data/Hora"]
        ):
            ctk.CTkLabel(
                self.table_frame,
                text=text,
                font=ctk.CTkFont(weight="bold"),
                text_color="gray",
            ).grid(row=0, column=col_idx, padx=10, pady=10, sticky="w")
        for row_idx, m in enumerate(self.auth.get_movimentacoes(), start=1):
            ctk.CTkLabel(self.table_frame, text=m[1]).grid(
                row=row_idx, column=0, padx=10, pady=5, sticky="w"
            )
            ctk.CTkLabel(self.table_frame, text=m[2]).grid(
                row=row_idx, column=1, padx=10, pady=5, sticky="w"
            )
            ctk.CTkLabel(
                self.table_frame,
                text=m[3],
                text_color="#2ECC71" if m[3] == "ENTRADA" else "#E74C3C",
                font=ctk.CTkFont(weight="bold"),
            ).grid(row=row_idx, column=2, padx=10, pady=5, sticky="w")
            ctk.CTkLabel(self.table_frame, text=f"{m[4]}").grid(
                row=row_idx, column=3, padx=10, pady=5, sticky="w"
            )
            ctk.CTkLabel(self.table_frame, text=m[5] or "-").grid(
                row=row_idx, column=4, padx=10, pady=5, sticky="w"
            )
            ctk.CTkLabel(self.table_frame, text=str(m[6])).grid(
                row=row_idx, column=5, padx=10, pady=5, sticky="w"
            )


# ==============================================================================
# VIEW: CLIENTES
# ==============================================================================
class ClientesView(ctk.CTkFrame):

    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.auth = AuthManager()
        self.id_cliente_em_edicao = None

        ctk.CTkLabel(
            self,
            text="Cadastro de Clientes (Faturamento & Nota Fiscal)",
            font=ctk.CTkFont(size=22, weight="bold"),
            anchor="w",
        ).pack(fill="x", pady=(0, 15))

        self.form_frame = ctk.CTkFrame(self, corner_radius=10)
        self.form_frame.pack(fill="x", pady=10)

        self.lbl_title = ctk.CTkLabel(
            self.form_frame,
            text="Cadastrar Novo Cliente",
            font=ctk.CTkFont(size=14, weight="bold"),
        )
        self.lbl_title.pack(anchor="w", padx=15, pady=(10, 5))

        fields_frame1 = ctk.CTkFrame(self.form_frame, fg_color="transparent")
        fields_frame1.pack(fill="x", padx=15, pady=5)
        fields_frame1.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self.txt_nome = ctk.CTkEntry(fields_frame1, placeholder_text="Nome / Razão Social *")
        self.txt_nome.grid(row=0, column=0, padx=3, sticky="ew")

        self.txt_cpf = ctk.CTkEntry(fields_frame1, placeholder_text="CPF / CNPJ")
        self.txt_cpf.grid(row=0, column=1, padx=3, sticky="ew")

        self.txt_ie = ctk.CTkEntry(fields_frame1, placeholder_text="Inscrição Estadual / RG")
        self.txt_ie.grid(row=0, column=2, padx=3, sticky="ew")

        self.txt_tel = ctk.CTkEntry(fields_frame1, placeholder_text="Telefone / WhatsApp")
        self.txt_tel.grid(row=0, column=3, padx=3, sticky="ew")

        fields_frame2 = ctk.CTkFrame(self.form_frame, fg_color="transparent")
        fields_frame2.pack(fill="x", padx=15, pady=5)
        fields_frame2.grid_columnconfigure((0, 1, 2, 3, 4, 5, 6), weight=1)

        self.txt_cep = ctk.CTkEntry(fields_frame2, placeholder_text="CEP")
        self.txt_cep.grid(row=0, column=0, padx=3, sticky="ew")

        self.txt_logradouro = ctk.CTkEntry(fields_frame2, placeholder_text="Endereço (Rua/Av)")
        self.txt_logradouro.grid(row=0, column=1, columnspan=2, padx=3, sticky="ew")

        self.txt_numero = ctk.CTkEntry(fields_frame2, placeholder_text="Nº")
        self.txt_numero.grid(row=0, column=3, padx=3, sticky="ew")

        self.txt_bairro = ctk.CTkEntry(fields_frame2, placeholder_text="Bairro")
        self.txt_bairro.grid(row=0, column=4, padx=3, sticky="ew")

        self.txt_cidade = ctk.CTkEntry(fields_frame2, placeholder_text="Cidade")
        self.txt_cidade.grid(row=0, column=5, padx=3, sticky="ew")

        self.txt_uf = ctk.CTkEntry(fields_frame2, placeholder_text="UF")
        self.txt_uf.grid(row=0, column=6, padx=3, sticky="ew")

        fields_frame3 = ctk.CTkFrame(self.form_frame, fg_color="transparent")
        fields_frame3.pack(fill="x", padx=15, pady=(5, 10))
        fields_frame3.grid_columnconfigure((0, 1), weight=1)

        self.txt_email = ctk.CTkEntry(fields_frame3, placeholder_text="E-mail para envio da NF-e")
        self.txt_email.grid(row=0, column=0, padx=3, sticky="ew")

        self.txt_limite = ctk.CTkEntry(fields_frame3, placeholder_text="Limite Crédito R$")
        self.txt_limite.grid(row=0, column=1, padx=3, sticky="ew")

        btn_actions_frame = ctk.CTkFrame(self.form_frame, fg_color="transparent")
        btn_actions_frame.pack(anchor="e", padx=15, pady=(0, 15))

        self.btn_cancelar = ctk.CTkButton(
            btn_actions_frame,
            text="Cancelar",
            fg_color="gray",
            hover_color="#555555",
            command=self._limpar_formulario,
        )
        self.btn_salvar = ctk.CTkButton(
            btn_actions_frame,
            text="Salvar Cliente",
            fg_color="#3498DB",
            hover_color="#2980B9",
            command=self._salvar_cliente,
        )
        self.btn_salvar.pack(side="right", padx=5)

        self.lbl_msg = ctk.CTkLabel(
            self.form_frame, text="", font=ctk.CTkFont(size=12, weight="bold")
        )
        self.lbl_msg.pack(pady=5)

        self.search_frame = ctk.CTkFrame(self, corner_radius=10)
        self.search_frame.pack(fill="x", pady=(10, 5))
        self.txt_busca = ctk.CTkEntry(
            self.search_frame, placeholder_text="🔍 Pesquisar cliente por nome, CPF ou cidade...", height=35
        )
        self.txt_busca.pack(
            side="left", fill="x", expand=True, padx=(15, 5), pady=10
        )
        self.txt_busca.bind(
            "<KeyRelease>",
            lambda event: self._render_tabela(
                clientes=(
                    self.auth.search_clientes(self.txt_busca.get().strip())
                    if self.txt_busca.get().strip()
                    else None
                )
            ),
        )

        self._render_tabela()

    def _salvar_cliente(self):
        n = self.txt_nome.get().strip()
        if not n:
            self.lbl_msg.configure(text="Nome/Razão Social obrigatório!", text_color="#E74C3C")
            return
        
        c = self.txt_cpf.get().strip()
        ie = self.txt_ie.get().strip()
        t = self.txt_tel.get().strip()
        cep = self.txt_cep.get().strip()
        log = self.txt_logradouro.get().strip()
        num = self.txt_numero.get().strip()
        bairro = self.txt_bairro.get().strip()
        cidade = self.txt_cidade.get().strip()
        uf = self.txt_uf.get().strip().upper()
        email = self.txt_email.get().strip()

        try:
            l = float(self.txt_limite.get().replace(",", "."))
        except ValueError:
            l = 0.0

        sucesso, msg = (
            self.auth.update_cliente_completo(
                self.id_cliente_em_edicao, n, c, ie, t, cep, log, num, bairro, cidade, uf, email, l
            )
            if self.id_cliente_em_edicao
            else self.auth.add_cliente_completo(
                n, c, ie, t, cep, log, num, bairro, cidade, uf, email, l
            )
        )

        if sucesso:
            self.lbl_msg.configure(text=msg, text_color="#2ECC71")
            self._limpar_formulario()
            self._render_tabela()
        else:
            self.lbl_msg.configure(text=msg, text_color="#E74C3C")

    def _carregar_para_edicao(self, cliente):
        self.id_cliente_em_edicao = cliente[0]
        self.txt_nome.delete(0, "end")
        self.txt_nome.insert(0, cliente[1] or "")
        self.txt_cpf.delete(0, "end")
        self.txt_cpf.insert(0, cliente[2] or "")
        self.txt_tel.delete(0, "end")
        self.txt_tel.insert(0, cliente[3] or "")
        
        self.txt_email.delete(0, "end")
        self.txt_email.insert(0, cliente[7] or "")
        self.txt_cep.delete(0, "end")
        self.txt_cep.insert(0, cliente[8] or "")
        self.txt_logradouro.delete(0, "end")
        self.txt_logradouro.insert(0, cliente[9] or "")
        self.txt_numero.delete(0, "end")
        self.txt_numero.insert(0, cliente[10] or "")
        self.txt_bairro.delete(0, "end")
        self.txt_bairro.insert(0, cliente[11] or "")
        self.txt_cidade.delete(0, "end")
        self.txt_cidade.insert(0, cliente[12] or "")
        self.txt_uf.delete(0, "end")
        self.txt_uf.insert(0, cliente[13] or "")
        self.txt_ie.delete(0, "end")
        self.txt_ie.insert(0, cliente[14] or "")

        lim_val = cliente[5] if len(cliente) > 5 else 0.0
        self.txt_limite.delete(0, "end")
        self.txt_limite.insert(0, f"{lim_val:.2f}")

        self.lbl_title.configure(text=f"Editando Cliente #{cliente[0]}")
        self.btn_salvar.configure(
            text="Salvar Alterações", fg_color="#F39C12", hover_color="#D68910"
        )
        self.btn_cancelar.pack(side="right", padx=5)

    def _excluir_cliente(self, id_cliente):
        if self.auth.delete_cliente(id_cliente)[0]:
            self._render_tabela()

    def _limpar_formulario(self):
        self.id_cliente_em_edicao = None
        for entry in [self.txt_nome, self.txt_cpf, self.txt_ie, self.txt_tel, 
                     self.txt_cep, self.txt_logradouro, self.txt_numero, 
                     self.txt_bairro, self.txt_cidade, self.txt_uf, 
                     self.txt_email, self.txt_limite]:
            entry.delete(0, "end")

        self.lbl_title.configure(text="Cadastrar Novo Cliente")
        self.btn_salvar.configure(
            text="Salvar Cliente", fg_color="#3498DB", hover_color="#2980B9"
        )
        self.btn_cancelar.pack_forget()

    def _render_tabela(self, clientes=None):
        if hasattr(self, "table_frame"):
            self.table_frame.destroy()

        self.table_frame = ctk.CTkFrame(self, corner_radius=10)
        self.table_frame.pack(fill="both", expand=True, pady=10)
        self.table_frame.grid_columnconfigure((0, 1, 2, 3, 4, 5), weight=1)

        headers = [
            "ID",
            "Nome / Razão Social",
            "CPF / CNPJ",
            "Cidade / UF",
            "Limite Crédito",
            "Ações",
        ]
        for col_idx, text in enumerate(headers):
            ctk.CTkLabel(
                self.table_frame,
                text=text,
                font=ctk.CTkFont(weight="bold"),
                text_color="gray",
            ).grid(row=0, column=col_idx, padx=10, pady=10, sticky="w")

        lista_clientes = clientes or self.auth.get_clientes()
        for row_idx, c in enumerate(lista_clientes, start=1):
            ctk.CTkLabel(self.table_frame, text=f"#{c[0]}").grid(
                row=row_idx, column=0, padx=10, pady=6, sticky="w"
            )
            ctk.CTkLabel(self.table_frame, text=c[1]).grid(
                row=row_idx, column=1, padx=10, pady=6, sticky="w"
            )
            ctk.CTkLabel(self.table_frame, text=c[2] or "-").grid(
                row=row_idx, column=2, padx=10, pady=6, sticky="w"
            )

            cidade_uf = f"{c[12]}/{c[13]}" if len(c) > 13 and c[12] else "-"
            ctk.CTkLabel(self.table_frame, text=cidade_uf).grid(
                row=row_idx, column=3, padx=10, pady=6, sticky="w"
            )

            lim = c[5] if len(c) > 5 else 0.0
            ctk.CTkLabel(
                self.table_frame,
                text=f"R$ {lim:.2f}",
                text_color="#2ECC71" if lim > 0 else "gray",
                font=ctk.CTkFont(weight="bold"),
            ).grid(row=row_idx, column=4, padx=10, pady=6, sticky="w")

            actions_frame = ctk.CTkFrame(self.table_frame, fg_color="transparent")
            actions_frame.grid(row=row_idx, column=5, padx=5, pady=2, sticky="w")

            ctk.CTkButton(
                actions_frame,
                text="✏️",
                width=30,
                height=25,
                fg_color="#F39C12",
                hover_color="#D68910",
                command=lambda cli=c: self._carregar_para_edicao(cli),
            ).pack(side="left", padx=2)
            ctk.CTkButton(
                actions_frame,
                text="🗑️",
                width=30,
                height=25,
                fg_color="#E74C3C",
                hover_color="#C0392B",
                command=lambda id_cli=c[0]: self._excluir_cliente(id_cli),
            ).pack(side="left", padx=2)


# ==============================================================================
# VIEW: ORÇAMENTOS, PDV, ATALHOS, HISTÓRICO, CADASTRO RÁPIDO & TROCAS
# ==============================================================================
class OrcamentoView(ctk.CTkFrame):

    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.auth = AuthManager()
        self.itens_carrinho = []
        self.saldo_cliente_atual = 0.0

        self.header_label = ctk.CTkLabel(
            self,
            text="Ponto de Vendas e Orçamentos",
            font=ctk.CTkFont(size=22, weight="bold"),
            anchor="w",
        )
        self.header_label.pack(fill="x", pady=(0, 15))

        self.cli_frame = ctk.CTkFrame(self, corner_radius=10)
        self.cli_frame.pack(fill="x", pady=5)

        ctk.CTkLabel(
            self.cli_frame, text="🔍 Cliente:", font=ctk.CTkFont(weight="bold")
        ).pack(side="left", padx=(15, 5), pady=15)
        self.txt_busca_cli = ctk.CTkEntry(
            self.cli_frame, placeholder_text="Filtrar cliente...", width=120
        )
        self.txt_busca_cli.pack(side="left", padx=5, pady=15)
        self.txt_busca_cli.bind(
            "<KeyRelease>", lambda event: self._filtrar_opcoes_clientes()
        )

        self.clientes_list = self.auth.get_clientes()
        self.clientes_filtrados = self.clientes_list
        cli_options = self._formatar_opcoes_clientes(self.clientes_list)

        self.cbo_cliente = ctk.CTkOptionMenu(
            self.cli_frame,
            values=cli_options,
            width=180,
            command=self._ao_selecionar_cliente,
        )
        self.cbo_cliente.pack(side="left", padx=5, pady=15)

        self.lbl_credito_cliente = ctk.CTkLabel(
            self.cli_frame, text="", font=ctk.CTkFont(weight="bold")
        )
        self.lbl_credito_cliente.pack(side="left", padx=(5, 5), pady=15)

        ctk.CTkLabel(
            self.cli_frame, text="🚗 Veículo / Obs:", font=ctk.CTkFont(weight="bold")
        ).pack(side="left", padx=(10, 5), pady=15)
        self.txt_veiculo_obs = ctk.CTkEntry(
            self.cli_frame, placeholder_text="Veículo ou obs...", width=140
        )
        self.txt_veiculo_obs.pack(side="left", padx=5, pady=15)

        ctk.CTkLabel(
            self.cli_frame, text="Pgto:", font=ctk.CTkFont(weight="bold")
        ).pack(side="left", padx=(10, 5), pady=15)
        self.cbo_pgto = ctk.CTkOptionMenu(
            self.cli_frame,
            values=[
                "Dinheiro",
                "Cartao de Credito",
                "Cartao de Debito",
                "PIX",
            ],
            width=110,
        )
        self.cbo_pgto.pack(side="left", padx=5, pady=15)

        self.txt_desconto = ctk.CTkEntry(
            self.cli_frame, placeholder_text="Desc. (%)", width=55
        )
        self.txt_desconto.pack(side="left", padx=5, pady=15)
        self.txt_desconto.insert(0, "0")
        self.txt_desconto.bind("<KeyRelease>", self._atualizar_total_tela)

        self.hist_cli_frame = ctk.CTkFrame(self, corner_radius=10, fg_color="#2C3E50")
        self.hist_cli_frame.pack(fill="x", pady=5)
        self.lbl_hist_cliente = ctk.CTkLabel(
            self.hist_cli_frame,
            text="📦 Histórico Recente do Cliente: Selecione um cliente para ver as últimas compras.",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#F39C12",
        )
        self.lbl_hist_cliente.pack(anchor="w", padx=15, pady=8)

        self.pecas_frame = ctk.CTkFrame(self, corner_radius=10)
        self.pecas_frame.pack(fill="x", pady=10)
        
        peca_top_header = ctk.CTkFrame(self.pecas_frame, fg_color="transparent")
        peca_top_header.pack(fill="x", padx=15, pady=(10, 2))
        ctk.CTkLabel(
            peca_top_header,
            text="Buscar Peça no Estoque (Atalho F2):",
            font=ctk.CTkFont(weight="bold"),
        ).pack(side="left")

        self.btn_nova_peca_rapida = ctk.CTkButton(
            peca_top_header,
            text="+ Nova Peça",
            width=90,
            height=25,
            fg_color="#27AE60",
            hover_color="#1E8449",
            command=self._abrir_cadastro_peca_rapido,
        )
        self.btn_nova_peca_rapida.pack(side="right")

        search_inputs_frame = ctk.CTkFrame(self.pecas_frame, fg_color="transparent")
        search_inputs_frame.pack(fill="x", padx=15, pady=(0, 10))
        self.txt_busca_peca = ctk.CTkEntry(
            search_inputs_frame, placeholder_text="🔍 Digite para pesquisar (F2)...", height=35
        )
        self.txt_busca_peca.pack(
            side="left", fill="x", expand=True, padx=(0, 10)
        )
        self.txt_busca_peca.bind(
            "<KeyRelease>", lambda event: self._filtrar_opcoes_pecas()
        )
        self.txt_qtd = ctk.CTkEntry(
            search_inputs_frame, placeholder_text="Qtd", width=60, height=35
        )
        self.txt_qtd.pack(side="left", padx=(0, 10))
        self.txt_qtd.insert(0, "1")
        self.btn_add = ctk.CTkButton(
            search_inputs_frame,
            text="+ Adicionar",
            fg_color="#E67E22",
            hover_color="#D35400",
            height=35,
            command=self._add_item,
        )
        self.btn_add.pack(side="left")

        self.pecas_list = self.auth.get_pecas()
        self.pecas_filtradas = self.pecas_list
        peca_options = self._formatar_opcoes_pecas(self.pecas_list)

        self.cbo_peca = ctk.CTkOptionMenu(
            self.pecas_frame, values=peca_options, height=35
        )
        self.cbo_peca.pack(fill="x", padx=15, pady=(0, 15))
        if peca_options:
            self.cbo_peca.set(peca_options[0])

        self.table_frame = ctk.CTkFrame(self, corner_radius=10)
        self.table_frame.pack(fill="both", expand=True, pady=10)

        totais_frame = ctk.CTkFrame(self, fg_color="transparent")
        totais_frame.pack(fill="x", pady=5)

        self.chk_usar_saldo = ctk.CTkCheckBox(
            totais_frame,
            text="Usar Saldo da Carteira (R$ 0.00)",
            fg_color="#F39C12",
            hover_color="#D68910",
            font=ctk.CTkFont(weight="bold"),
            command=self._atualizar_total_tela,
        )
        self.chk_usar_saldo.pack(side="left", padx=15)

        self.lbl_total = ctk.CTkLabel(
            totais_frame,
            text="VALOR TOTAL: R$ 0.00",
            font=ctk.CTkFont(size=18, weight="bold"),
        )
        self.lbl_total.pack(side="right", padx=15)

        self.lbl_alerta_margem = ctk.CTkLabel(
            self, text="", font=ctk.CTkFont(size=12, weight="bold"), text_color="#E74C3C"
        )
        self.lbl_alerta_margem.pack(anchor="w", padx=15, pady=2)

        actions_bottom_frame = ctk.CTkFrame(self, fg_color="transparent")
        actions_bottom_frame.pack(fill="x", pady=10)

        self.btn_pdf = ctk.CTkButton(
            actions_bottom_frame,
            text="📄 Orçamento (A4)",
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color="#34495E",
            hover_color="#2C3E50",
            height=45,
            command=self._gerar_pdf,
        )
        self.btn_pdf.pack(side="left", fill="x", expand=True, padx=2)
        
        self.btn_req = ctk.CTkButton(
            actions_bottom_frame,
            text="📋 Requisição (F5 - FIADO)",
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color="#8E44AD",
            hover_color="#732D91",
            height=45,
            command=self._gerar_requisicao,
        )
        self.btn_req.pack(side="left", fill="x", expand=True, padx=2)
        
        self.btn_wpp = ctk.CTkButton(
            actions_bottom_frame,
            text="📱 WhatsApp",
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color="#25D366",
            hover_color="#128C7E",
            text_color="white",
            height=45,
            command=self._enviar_whatsapp,
        )
        self.btn_wpp.pack(side="left", fill="x", expand=True, padx=2)
        
        self.btn_venda = ctk.CTkButton(
            actions_bottom_frame,
            text="💰 Finalizar (F4 - À VISTA)",
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color="#27AE60",
            hover_color="#1E8449",
            height=45,
            command=self._finalizar_venda,
        )
        self.btn_venda.pack(side="left", fill="x", expand=True, padx=2)

        self.btn_devolucao = ctk.CTkButton(
            actions_bottom_frame,
            text="🔄 Trocas / Devoluções",
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color="#C0392B",
            hover_color="#962D22",
            height=45,
            command=self._abrir_modal_devolucao,
        )
        self.btn_devolucao.pack(side="left", fill="x", expand=True, padx=2)

        self.lbl_msg = ctk.CTkLabel(
            self, text="", font=ctk.CTkFont(size=12, weight="bold")
        )
        self.lbl_msg.pack(pady=5)

        self.winfo_toplevel().bind("<F2>", lambda e: self.txt_busca_peca.focus())
        self.winfo_toplevel().bind("<F4>", lambda e: self._finalizar_venda())
        self.winfo_toplevel().bind("<F5>", lambda e: self._gerar_requisicao())

        if cli_options:
            self._ao_selecionar_cliente(cli_options[0])
        self._render_carrinho()

    def _ao_selecionar_cliente(self, selecao_str):
        cliente_id = self._obter_cliente_selecionado_id()
        self.txt_veiculo_obs.delete(0, "end")

        limite, pendente, disponivel, saldo_credito = self.auth.obter_limite_e_saldo(
            cliente_id
        )

        if limite > 0:
            self.lbl_credito_cliente.configure(
                text=f"Crédito Disp: R$ {disponivel:.2f}",
                text_color="#2ECC71" if disponivel > 0 else "#E74C3C",
            )
        else:
            self.lbl_credito_cliente.configure(
                text="S/ Crédito", text_color="#E74C3C"
            )

        self.saldo_cliente_atual = saldo_credito
        if saldo_credito > 0:
            self.chk_usar_saldo.configure(
                text=f"Usar Carteira (R$ {saldo_credito:.2f})", state="normal"
            )
        else:
            self.chk_usar_saldo.deselect()
            self.chk_usar_saldo.configure(
                text="Carteira (R$ 0.00)", state="disabled"
            )

        try:
            historico_compras = self.auth.obter_historico_compras_cliente(cliente_id)
            if historico_compras:
                resumo_hist = " | ".join([f"#{h[0]} ({h[1]}) - R$ {h[2]:.2f}" for h in historico_compras[:3]])
                self.lbl_hist_cliente.configure(text=f"📦 Últimas Compras do Cliente: {resumo_hist}", text_color="#2ECC71")
            else:
                self.lbl_hist_cliente.configure(text="📦 Histórico Recente do Cliente: Nenhuma compra anterior registrada.", text_color="gray")
        except:
            self.lbl_hist_cliente.configure(text="📦 Histórico Recente do Cliente: Indisponível.", text_color="gray")

        self._atualizar_total_tela()

    def _formatar_opcoes_clientes(self, lista):
        return [f"#{c[0]} - {c[1]}" for c in lista] or ["Nenhum cliente"]

    def _filtrar_opcoes_clientes(self):
        termo = self.txt_busca_cli.get().strip()
        self.clientes_filtrados = (
            self.auth.search_clientes(termo) if termo else self.auth.get_clientes()
        )
        opcoes = self._formatar_opcoes_clientes(self.clientes_filtrados)
        self.cbo_cliente.configure(values=opcoes)
        if opcoes:
            self.cbo_cliente.set(opcoes[0])
            self._ao_selecionar_cliente(opcoes[0])

    def _formatar_opcoes_pecas(self, lista):
        opcoes = []
        for p in lista:
            permite = p[9] if len(p) > 9 and p[9] is not None else True
            aviso_desc = "" if permite else " (S/ Desconto)"
            cod_alt = f" [Equiv: {p[10]}]" if len(p) > 10 and p[10] else ""
            opcoes.append(
                f"{p[1]} - {p[2]}{cod_alt} | R$ {p[4]:.2f} (Estoque: {p[5]}un){aviso_desc}"
            )
        return opcoes or ["Nenhuma peça"]

    def _filtrar_opcoes_pecas(self):
        termo = self.txt_busca_peca.get().strip()
        self.pecas_filtradas = (
            self.auth.search_pecas(termo) if termo else self.auth.get_pecas()
        )
        opcoes = self._formatar_opcoes_pecas(self.pecas_filtradas)
        self.cbo_peca.configure(values=opcoes)
        if opcoes:
            self.cbo_peca.set(opcoes[0])

    def _abrir_cadastro_peca_rapido(self):
        top = ctk.CTkToplevel(self)
        top.title("Cadastro Rápido de Peça")
        top.geometry("400X460")
        top.grab_set()

        ctk.CTkLabel(top, text="Novo Item no Caixa", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=10)

        txt_c = ctk.CTkEntry(top, placeholder_text="Código da Peça *")
        txt_c.pack(fill="x", padx=20, pady=5)
        txt_ca = ctk.CTkEntry(top, placeholder_text="Cód. Equivalentes (separados por vírgula)")
        txt_ca.pack(fill="x", padx=20, pady=5)
        txt_n = ctk.CTkEntry(top, placeholder_text="Descrição / Nome *")
        txt_n.pack(fill="x", padx=20, pady=5)
        txt_a = ctk.CTkEntry(top, placeholder_text="Aplicação (ex: Gol/Palio)")
        txt_a.pack(fill="x", padx=20, pady=5)
        txt_pc = ctk.CTkEntry(top, placeholder_text="Preço Custo R$")
        txt_pc.pack(fill="x", padx=20, pady=5)
        txt_pv = ctk.CTkEntry(top, placeholder_text="Preço Venda R$ *")
        txt_pv.pack(fill="x", padx=20, pady=5)
        txt_est = ctk.CTkEntry(top, placeholder_text="Quantidade Estoque *")
        txt_est.pack(fill="x", padx=20, pady=5)
        txt_est.insert(0, "10")

        lbl_m = ctk.CTkLabel(top, text="", font=ctk.CTkFont(size=12, weight="bold"))
        lbl_m.pack(pady=5)

        def salvar_peca_express():
            c = txt_c.get().strip()
            ca = txt_ca.get().strip()
            n = txt_n.get().strip()
            a = txt_a.get().strip()
            try:
                pc = float(txt_pc.get().replace(",", ".") or "0")
                pv = float(txt_pv.get().replace(",", ".") or "0")
                est = int(txt_est.get() or "0")
            except ValueError:
                lbl_m.configure(text="Valores numéricos inválidos!", text_color="#E74C3C")
                return

            if not c or not n or pv <= 0:
                lbl_m.configure(text="Preencha código, nome e preço de venda!", text_color="#E74C3C")
                return

            sucesso, msg = self.auth.add_peca(c, n, a, pv, est, localizacao="Balcão", preco_custo=pc, permite_desconto=True, codigos_alternativos=ca)
            if sucesso:
                messagebox.showinfo("Sucesso", "Peça cadastrada e pronta para uso!")
                self.pecas_list = self.auth.get_pecas()
                self.pecas_filtradas = self.pecas_list
                self._filtrar_opcoes_pecas()
                top.destroy()
            else:
                lbl_m.configure(text=msg, text_color="#E74C3C")

        ctk.CTkButton(top, text="Salvar e Inserir no Caixa", fg_color="#27AE60", command=salvar_peca_express).pack(pady=10)

    def _abrir_modal_devolucao(self):
        top = ctk.CTkToplevel(self)
        top.title("Central de Trocas e Devoluções")
        top.geometry("500X400")
        top.grab_set()

        ctk.CTkLabel(top, text="Estorno / Devolução de Venda", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=10)
        
        frame_busca = ctk.CTkFrame(top, fg_color="transparent")
        frame_busca.pack(fill="x", padx=15, pady=5)
        
        txt_vid = ctk.CTkEntry(frame_busca, placeholder_text="Digite o Nº da Venda original...", width=250)
        txt_vid.pack(side="left", padx=(0, 10))

        lbl_res = ctk.CTkLabel(top, text="", font=ctk.CTkFont(size=13, weight="bold"))
        lbl_res.pack(pady=10)

        def processar_estorno():
            try:
                vid_int = int(txt_vid.get().strip())
            except ValueError:
                lbl_res.configure(text="Número de venda inválido!", text_color="#E74C3C")
                return

            if messagebox.askyesno("Confirmar", f"Deseja estornar os itens da venda #{vid_int} de volta ao estoque e gerar crédito?"):
                sucesso, msg = self.auth.processar_devolucao_venda(vid_int)
                if sucesso:
                    lbl_res.configure(text=msg, text_color="#2ECC71")
                    messagebox.showinfo("Sucesso", msg)
                    top.destroy()
                else:
                    lbl_res.configure(text=msg, text_color="#E74C3C")

        ctk.CTkButton(frame_busca, text="Processar Estorno", fg_color="#E74C3C", command=processar_estorno).pack(side="left")

    def _add_item(self):
        if not self.pecas_filtradas:
            return
        selected_text = self.cbo_peca.get()
        if selected_text in [
            "Nenhuma peça encontrada",
            "Nenhuma peça no estoque",
        ]:
            return
        for p in self.pecas_filtradas:
            if f"{p[1]} - {p[2]}" in selected_text:
                qtd_str = self.txt_qtd.get()
                qtd = (
                    int(qtd_str) if qtd_str.isdigit() and int(qtd_str) > 0 else 1
                )
                permite_desc = p[9] if len(p) > 9 and p[9] is not None else True
                preco_custo_item = p[8] if len(p) > 8 and p[8] is not None else 0.0

                if p[4] < preco_custo_item:
                    self.lbl_alerta_margem.configure(text=f"⚠️ ALERTA: A peça {p[1]} está com preço de venda abaixo do custo!")
                else:
                    self.lbl_alerta_margem.configure(text="")

                self.itens_carrinho.append({
                    "codigo": p[1],
                    "nome": p[2],
                    "qtd": qtd,
                    "preco": p[4],
                    "subtotal": p[4] * qtd,
                    "permite_desconto": permite_desc,
                })
                break
        self._render_carrinho()

    def _render_carrinho(self):
        for widget in self.table_frame.winfo_children():
            widget.destroy()
        self.table_frame.grid_columnconfigure((0, 1, 2, 3, 4, 5, 6), weight=1)
        for col_idx, text in enumerate([
            "Cód. Peça",
            "Descrição",
            "Qtd",
            "Preço Unit.",
            "Subtotal",
            "Desc. Auto?",
            "Ação",
        ]):
            ctk.CTkLabel(
                self.table_frame,
                text=text,
                font=ctk.CTkFont(weight="bold"),
                text_color="gray",
            ).grid(row=0, column=col_idx, padx=15, pady=10, sticky="w")
        for row_idx, item in enumerate(self.itens_carrinho, start=1):
            permite = item.get("permite_desconto", True)
            ctk.CTkLabel(self.table_frame, text=item["codigo"]).grid(
                row=row_idx, column=0, padx=15, pady=5, sticky="w"
            )
            ctk.CTkLabel(self.table_frame, text=item["nome"]).grid(
                row=row_idx, column=1, padx=15, pady=5, sticky="w"
            )
            ctk.CTkLabel(self.table_frame, text=str(item["qtd"])).grid(
                row=row_idx, column=2, padx=15, pady=5, sticky="w"
            )
            ctk.CTkLabel(
                self.table_frame, text=f"R$ {item['preco']:.2f}"
            ).grid(row=row_idx, column=3, padx=15, pady=5, sticky="w")
            ctk.CTkLabel(
                self.table_frame, text=f"R$ {item['subtotal']:.2f}"
            ).grid(row=row_idx, column=4, padx=15, pady=5, sticky="w")
            ctk.CTkLabel(
                self.table_frame,
                text="Sim" if permite else "Não",
                text_color="#2ECC71" if permite else "#E74C3C",
                font=ctk.CTkFont(weight="bold"),
            ).grid(row=row_idx, column=5, padx=15, pady=5, sticky="w")

            ctk.CTkButton(
                self.table_frame,
                text="❌",
                width=30,
                height=25,
                fg_color="#E74C3C",
                hover_color="#C0392B",
                command=lambda idx=row_idx - 1: self._reimprimir_carrinho_index(idx),
            ).grid(row=row_idx, column=6, padx=15, pady=5, sticky="w")
        self._atualizar_total_tela()

    def _reimprimir_carrinho_index(self, index):
        if 0 <= index < len(self.itens_carrinho):
            self.itens_carrinho.pop(index)
            self._render_carrinho()

    def _obter_cliente_selecionado_id(self):
        if not self.clientes_filtrados:
            return 1
        sel = self.cbo_cliente.get()
        if "#" in sel:
            try:
                return int(sel.split(" - ")[0].replace("#", ""))
            except:
                pass
        return 1

    def _atualizar_total_tela(self, event=None):
        total_bruto = sum(i["subtotal"] for i in self.itens_carrinho)

        subtotal_elegivel = sum(
            i["subtotal"] for i in self.itens_carrinho if i.get("permite_desconto", True)
        )

        try:
            desconto_perc = float(self.txt_desconto.get().replace(",", "."))
        except ValueError:
            desconto_perc = 0.0

        valor_desconto = subtotal_elegivel * (desconto_perc / 100.0)
        total_com_desc = max(0.0, total_bruto - valor_desconto)

        usar_saldo = 0.0
        if self.chk_usar_saldo.get() == 1:
            usar_saldo = min(self.saldo_cliente_atual, total_com_desc)

        total_final = max(0.0, total_com_desc - usar_saldo)

        texto = f"SUBTOTAL: R$ {total_bruto:.2f}"
        if valor_desconto > 0:
            texto += f" | DESC R$ {valor_desconto:.2f}"
        if usar_saldo > 0:
            texto += f" | CARTEIRA: -R$ {usar_saldo:.2f}"
        texto += f" | TOTAL A PAGAR: R$ {total_final:.2f}"

        self.lbl_total.configure(text=texto)

    def _finalizar_venda(self):
        if not self.itens_carrinho:
            self.lbl_msg.configure(text="Carrinho vazio!", text_color="#E74C3C")
            return
        cliente_id = self._obter_cliente_selecionado_id()

        total_bruto = sum(i["subtotal"] for i in self.itens_carrinho)
        subtotal_elegivel = sum(
            i["subtotal"] for i in self.itens_carrinho if i.get("permite_desconto", True)
        )
        try:
            desconto_perc = float(self.txt_desconto.get().replace(",", "."))
        except ValueError:
            desconto_perc = 0.0
        valor_desconto = subtotal_elegivel * (desconto_perc / 100.0)
        total_com_desc = max(0.0, total_bruto - valor_desconto)

        usar_saldo = (
            min(self.saldo_cliente_atual, total_com_desc)
            if self.chk_usar_saldo.get() == 1
            else 0.0
        )
        total_final = max(0.0, total_com_desc - usar_saldo)

        resultado = self.auth.registrar_venda(
            cliente_id=cliente_id,
            itens=self.itens_carrinho,
            total=total_final,
            desconto=valor_desconto,
            forma_pgto=self.cbo_pgto.get(),
            status_pgto="PAGO",
            veiculo_obs=self.txt_veiculo_obs.get().strip(),
            usar_saldo=usar_saldo,
        )

        if isinstance(resultado, tuple) and len(resultado) == 3:
            sucesso, vid, msg = resultado
        else:
            sucesso, msg = False, "Erro ao registrar."

        if sucesso:
            self.lbl_msg.configure(text=msg, text_color="#2ECC71")
            
            if messagebox.askyesno("Impressão", "Deseja imprimir o cupom térmico de venda (80mm)?"):
                cli_info = {"nome": "Consumidor Final", "cpf": "N/A", "telefone": "N/A", "veiculo": self.txt_veiculo_obs.get()}
                for c in self.auth.get_clientes():
                    if c[0] == cliente_id:
                        cli_info["nome"] = c[1]
                        cli_info["cpf"] = c[2] or "N/A"
                username, _ = self.auth.obter_usuario_sessao()
                PDFGenerator.gerar_cupom_termico(cli_info, self.itens_carrinho, total_final, vendedor=username, num_req=f"{vid:04d}")

            self.itens_carrinho = []
            self.txt_desconto.delete(0, "end")
            self.txt_desconto.insert(0, "0")
            self.chk_usar_saldo.deselect()
            self._render_carrinho()
            self._ao_selecionar_cliente("")
        else:
            self.lbl_msg.configure(text=msg, text_color="#E74C3C")

    def _gerar_requisicao(self):
        if not self.itens_carrinho:
            self.lbl_msg.configure(text="Carrinho vazio!", text_color="#E74C3C")
            return
        cliente_id = self._obter_cliente_selecionado_id()
        veiculo_obs = self.txt_veiculo_obs.get().strip() or "N/A"

        cli_info = {
            "nome": "Consumidor Final",
            "cpf": "N/A",
            "telefone": "N/A",
            "veiculo": veiculo_obs,
        }
        for c in self.auth.get_clientes():
            if c[0] == cliente_id:
                cli_info["nome"] = c[1]
                cli_info["cpf"] = c[2] or "N/A"
                cli_info["telefone"] = c[3] or "N/A"
                break

        total_bruto = sum(i["subtotal"] for i in self.itens_carrinho)
        subtotal_elegivel = sum(
            i["subtotal"] for i in self.itens_carrinho if i.get("permite_desconto", True)
        )
        try:
            desconto_perc = float(self.txt_desconto.get().replace(",", "."))
        except ValueError:
            desconto_perc = 0.0
        valor_desconto = subtotal_elegivel * (desconto_perc / 100.0)
        total_com_desc = max(0.0, total_bruto - valor_desconto)

        usar_saldo = (
            min(self.saldo_cliente_atual, total_com_desc)
            if self.chk_usar_saldo.get() == 1
            else 0.0
        )
        total_final = max(0.0, total_com_desc - usar_saldo)
        username, _ = self.auth.obter_usuario_sessao()

        resultado = self.auth.registrar_venda(
            cliente_id=cliente_id,
            itens=self.itens_carrinho,
            total=total_final,
            desconto=valor_desconto,
            forma_pgto=self.cbo_pgto.get(),
            status_pgto="PENDENTE",
            veiculo_obs=veiculo_obs,
            usar_saldo=usar_saldo,
        )

        if isinstance(resultado, tuple) and len(resultado) == 3:
            sucesso, num_req, msg_venda = resultado
        else:
            sucesso, num_req, msg_venda = False, 1, "Erro ao gerar requisição."

        if sucesso:
            PDFGenerator.gerar_requisicao(
                cli_info,
                self.itens_carrinho,
                total_final,
                vendedor=username,
                num_req=f"{num_req:04d}",
            )
            self.lbl_msg.configure(
                text=f"Requisição #{num_req:04d} lançada!", text_color="#8E44AD"
            )
            self.itens_carrinho = []
            self.txt_desconto.delete(0, "end")
            self.txt_desconto.insert(0, "0")
            self.chk_usar_saldo.deselect()
            self._render_carrinho()
            self._ao_selecionar_cliente("")
        else:
            self.lbl_msg.configure(text=msg_venda, text_color="#E74C3C")

    def _enviar_whatsapp(self):
        if not self.itens_carrinho:
            return
        cliente_id = self._obter_cliente_selecionado_id()
        cli_info = {"nome": "Cliente Balcão", "telefone": ""}
        for c in self.auth.get_clientes():
            if c[0] == cliente_id:
                cli_info = {"nome": c[1], "telefone": c[3] or ""}
                break

        phone = "".join(filter(str.isdigit, str(cli_info["telefone"])))
        if not phone:
            self.lbl_msg.configure(
                text="Cliente não possui WhatsApp!", text_color="#E74C3C"
            )
            return
        if len(phone) in (10, 11) and not phone.startswith("55"):
            phone = "55" + phone

        total_bruto = sum(i["subtotal"] for i in self.itens_carrinho)
        subtotal_elegivel = sum(
            i["subtotal"] for i in self.itens_carrinho if i.get("permite_desconto", True)
        )
        try:
            desconto_perc = float(self.txt_desconto.get().replace(",", "."))
        except ValueError:
            desconto_perc = 0.0
        valor_desconto = subtotal_elegivel * (desconto_perc / 100.0)
        total_com_desc = max(0.0, total_bruto - valor_desconto)

        usar_saldo = (
            min(self.saldo_cliente_atual, total_com_desc)
            if self.chk_usar_saldo.get() == 1
            else 0.0
        )
        total_final = max(0.0, total_com_desc - usar_saldo)

        itens_txt = "\n".join([
            f"• *{i['nome']}* ({i['codigo']}) - {i['qtd']}x R$ {i['preco']:.2f} = R$ {i['subtotal']:.2f}"
            for i in self.itens_carrinho
        ])
        msg = (
            f"🚗 *MINAS AUTO PEÇAS*\n-----------------------------------\nOlá, *{cli_info['nome']}*!\n\nSegue o resumo do seu pedido:\n\n*Itens:*\n{itens_txt}\n\n"
        )
        if valor_desconto > 0:
            msg += f"• Desconto aplicado: - R$ {valor_desconto:.2f}\n"
        if usar_saldo > 0:
            msg += f"• Saldo da Carteira: - R$ {usar_saldo:.2f}\n"
        msg += (
            f"💰 *Total Final:* R$ {total_final:.2f}\n💳 *Forma de Pagamento:* {self.cbo_pgto.get()}\n\nFicamos à disposição!"
        )

        try:
            webbrowser.open(
                f"https://wa.me/{phone}?text={urllib.parse.quote(msg)}"
            )
        except Exception as e:
            self.lbl_msg.configure(text=f"Erro: {str(e)}", text_color="#E74C3C")

    def _gerar_pdf(self):
        if not self.itens_carrinho:
            return
        cliente_id = self._obter_cliente_selecionado_id()
        cli_info = {
            "nome": "Consumidor Final",
            "cpf": "N/A",
            "telefone": "N/A",
            "veiculo": self.txt_veiculo_obs.get().strip() or "N/A",
        }

        total_bruto = sum(i["subtotal"] for i in self.itens_carrinho)
        subtotal_elegivel = sum(
            i["subtotal"] for i in self.itens_carrinho if i.get("permite_desconto", True)
        )
        try:
            desconto_perc = float(self.txt_desconto.get().replace(",", "."))
        except ValueError:
            desconto_perc = 0.0
        valor_desconto = subtotal_elegivel * (desconto_perc / 100.0)
        total_com_desc = max(0.0, total_bruto - valor_desconto)

        usar_saldo = (
            min(self.saldo_cliente_atual, total_com_desc)
            if self.chk_usar_saldo.get() == 1
            else 0.0
        )
        total_final = max(0.0, total_com_desc - usar_saldo)

        username, _ = self.auth.obter_usuario_sessao()
        PDFGenerator.gerar_orcamento(
            cli_info, self.itens_carrinho, total_final, vendedor=username
        )
        self.lbl_msg.configure(text="Orçamento gerado!", text_color="#2ECC71")


# ==============================================================================
# VIEW: CONSULTA DE PLACA
# ==============================================================================
class ConsultaPlacaView(ctk.CTkFrame):

    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.auth = AuthManager()

        ctk.CTkLabel(
            self,
            text="Consulta de Placa & Veículos",
            font=ctk.CTkFont(size=22, weight="bold"),
            anchor="w",
        ).pack(fill="x", pady=(0, 15))

        card_form = ctk.CTkFrame(self, corner_radius=10)
        card_form.pack(fill="x", pady=10)

        ctk.CTkLabel(
            card_form,
            text="Digite a placa do veículo para consultar na base de dados:",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).pack(anchor="w", padx=20, pady=(15, 5))

        input_box = ctk.CTkFrame(card_form, fg_color="transparent")
        input_box.pack(fill="x", padx=20, pady=(5, 20))

        self.txt_placa_input = ctk.CTkEntry(
            input_box, placeholder_text="Ex: ABC1D23 ou ABC1234", height=40, width=250
        )
        self.txt_placa_input.pack(side="left", padx=(0, 10))
        self.txt_placa_input.bind("<Return>", lambda e: self._consultar())

        self.btn_consultar = ctk.CTkButton(
            input_box,
            text="🔍 Consultar Placa",
            height=40,
            fg_color="#3498DB",
            hover_color="#2980B9",
            command=self._consultar,
        )
        self.btn_consultar.pack(side="left")

        self.resultado_frame = ctk.CTkFrame(self, corner_radius=10, fg_color="#2C3E50")
        self.resultado_frame.pack(fill="both", expand=True, pady=10)

        self.lbl_resultado = ctk.CTkLabel(
            self.resultado_frame,
            text="Nenhuma consulta realizada no momento.\nDigite a placa acima e clique em Consultar.",
            font=ctk.CTkFont(size=14),
            text_color="gray",
        )
        self.lbl_resultado.pack(padx=20, pady=40)

    def _consultar(self):
        placa = self.txt_placa_input.get().strip()
        if not placa:
            messagebox.showwarning("Aviso", "Digite uma placa válida!")
            return

        sucesso, resultado = self.auth.consultar_placa_veiculo(placa)
        if sucesso:
            self.lbl_resultado.configure(
                text=f"VEÍCULO ENCONTRADO:\n\n🚗 {resultado}\n🏷️ Placa: {placa.upper()}",
                text_color="#2ECC71",
                font=ctk.CTkFont(size=16, weight="bold")
            )
        else:
            self.lbl_resultado.configure(
                text=f"Resultado: {resultado}",
                text_color="#E74C3C",
                font=ctk.CTkFont(size=14, weight="bold")
            )


# ==============================================================================
# VIEW: CHAT INTELIGENTE DE BALCÃO (IA)
# ==============================================================================
class ChatIAView(ctk.CTkFrame):

    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        from ai_assistant import AIAssistant

        self.ai = AIAssistant()

        ctk.CTkLabel(
            self,
            text="🤖 Assistente de Balcão (IA)",
            font=ctk.CTkFont(size=22, weight="bold"),
            anchor="w",
        ).pack(fill="x", pady=(0, 15))

        self.chat_container = ctk.CTkScrollableFrame(
            self, corner_radius=10, fg_color="#1E1E1E", height=500
        )
        self.chat_container.pack(fill="both", expand=True, pady=5)

        self._adicionar_mensagem(
            "🤖 IA Minas:",
            "Olá! Sou o assistente inteligente da Minas Auto Peças. Como posso ajudar com o estoque, preços ou aplicações de peças hoje?",
            "#3498DB",
        )

        input_frame = ctk.CTkFrame(self, fg_color="transparent")
        input_frame.pack(fill="x", pady=10)

        self.txt_pergunta = ctk.CTkEntry(
            input_frame,
            placeholder_text=(
                "Digite sua dúvida (ex: Tem pastilha de freio para o Gol?)..."
            ),
            height=40,
        )
        self.txt_pergunta.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.txt_pergunta.bind("<Return>", lambda event: self._enviar_pergunta())

        self.btn_enviar = ctk.CTkButton(
            input_frame,
            text="Enviar Pergunta 🚀",
            fg_color="#27AE60",
            hover_color="#1E8449",
            height=40,
            command=self._enviar_pergunta,
        )
        self.btn_enviar.pack(side="right")

    def _adicionar_mensagem(self, remetente, texto, cor):
        msg_frame = ctk.CTkFrame(
            self.chat_container, fg_color="#2C3E50", corner_radius=8
        )
        msg_frame.pack(fill="x", padx=10, pady=5)

        ctk.CTkLabel(
            msg_frame,
            text=remetente,
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=cor,
        ).pack(anchor="w", padx=10, pady=(5, 0))
        ctk.CTkLabel(
            msg_frame,
            text=texto,
            font=ctk.CTkFont(size=13),
            text_color="white",
            wraplength=700,
            justify="left",
        ).pack(anchor="w", padx=10, pady=(0, 5))

    def _enviar_pergunta(self):
        pergunta = self.txt_pergunta.get().strip()
        if not pergunta:
            return

        self._adicionar_mensagem("👤 Balconista:", pergunta, "#E67E22")
        self.txt_pergunta.delete(0, "end")

        resposta = self.ai.perguntar_ao_balconista(pergunta)
        self._adicionar_mensagem("🤖 IA Minas:", resposta, "#2ECC71")


# ==============================================================================
# DASHBOARD FRAME PRINCIPAL
# ==============================================================================
class DashboardFrame(ctk.CTkFrame):

    def __init__(self, parent, username, on_logout):
        super().__init__(parent, fg_color="transparent")
        self.auth = AuthManager()
        self.on_logout = on_logout
        self.username, self.nivel_acesso = self.auth.obter_usuario_sessao()
        self.current_view = None
        self._create_sidebar()
        
        # Ajustado para preencher 100% da área útil do dashboard horizontal e verticalmente
        self.content_container = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.content_container.pack(
            side="right", fill="both", expand=True, padx=20, pady=20
        )

        if self.nivel_acesso == "Caixa":
            self.show_view("orcamento")
        else:
            self.show_view("orcamento")
            
        
# Cria o texto do relógio GIGANTE diretamente dentro da barra lateral
        self.label_relogio = ctk.CTkLabel(
            self.sidebar_frame, # O pai passa a ser a barra lateral (assim assume a cor exata de fundo)
            text="", 
            font=("Arial", 26, "bold"), 
            text_color=("black", "white"),
            fg_color="transparent", 
            justify="center"
        )
        # Posiciona perfeitamente ao centro da barra lateral (relx=0.5)
        self.label_relogio.place(relx=0.5, rely=0.70, anchor="center")
        
        # Dá o arranque no relógio
        self.iniciar_relogio()

    def _create_sidebar(self):
        self.sidebar_frame = ctk.CTkFrame(self, width=220, corner_radius=0)
        self.sidebar_frame.pack(side="left", fill="y")
        self.sidebar_frame.pack_propagate(False)
        ctk.CTkLabel(
            self.sidebar_frame,
            text="MINAS AUTO PEÇAS",
            font=ctk.CTkFont(family="Arial", size=16, weight="bold"),
        ).pack(pady=(20, 20), padx=10, anchor="w")

        if self.nivel_acesso in ["Admin", "Caixa"]:
            self.btn_relatorios = ctk.CTkButton(
                self.sidebar_frame,
                text="📈 Indicadores & Caixa",
                anchor="w",
                fg_color="transparent",
                text_color=("gray10", "gray90"),
                command=lambda: self.show_view("relatorios"),
            )
            self.btn_relatorios.pack(fill="x", padx=15, pady=3)

        if self.nivel_acesso == "Admin":
            self.btn_vendedores = ctk.CTkButton(
                self.sidebar_frame,
                text="👥 Vendedores / Equipe",
                anchor="w",
                fg_color="transparent",
                text_color=("gray10", "gray90"),
                command=lambda: self.show_view("vendedores"),
            )
            self.btn_vendedores.pack(fill="x", padx=15, pady=3)

        if self.nivel_acesso in ["Admin", "Vendedor"]:
            self.btn_relatorio_vendas = ctk.CTkButton(
                self.sidebar_frame,
                text="📊 Vendas por Vendedor",
                anchor="w",
                fg_color="transparent",
                text_color=("gray10", "gray90"),
                command=lambda: self.show_view("relatorio_vendas"),
            )
            self.btn_relatorio_vendas.pack(fill="x", padx=15, pady=3)
            self.btn_chat = ctk.CTkButton(
                self.sidebar_frame,
                text="🤖 Chat IA Balcão",
                anchor="w",
                fg_color="transparent",
                text_color=("gray10", "gray90"),
                command=lambda: self.show_view("chat_ia"),
            )
            self.btn_chat.pack(fill="x", padx=15, pady=3)

        if self.nivel_acesso in ["Admin", "Vendedor", "Caixa"]:
            self.btn_contas = ctk.CTkButton(
                self.sidebar_frame,
                text="💳 Contas e Crédito",
                anchor="w",
                fg_color="transparent",
                text_color=("gray10", "gray90"),
                command=lambda: self.show_view("contas"),
            )
            self.btn_contas.pack(fill="x", padx=15, pady=3)

        if self.nivel_acesso != "Caixa":
            self.btn_pecas = ctk.CTkButton(
                self.sidebar_frame,
                text="📦 Estoque de Peças",
                anchor="w",
                fg_color="transparent",
                text_color=("gray10", "gray90"),
                command=lambda: self.show_view("pecas"),
            )
            self.btn_pecas.pack(fill="x", padx=15, pady=3)
            self.btn_movimentacao = ctk.CTkButton(
                self.sidebar_frame,
                text="🔄 Entrada / Saída",
                anchor="w",
                fg_color="transparent",
                text_color=("gray10", "gray90"),
                command=lambda: self.show_view("movimentacao"),
            )
            self.btn_movimentacao.pack(fill="x", padx=15, pady=3)

        if self.nivel_acesso in ["Admin", "Vendedor", "Caixa"]:
            self.btn_clientes = ctk.CTkButton(
                self.sidebar_frame,
                text="👤 Clientes",
                anchor="w",
                fg_color="transparent",
                text_color=("gray10", "gray90"),
                command=lambda: self.show_view("clientes"),
            )
            self.btn_clientes.pack(fill="x", padx=15, pady=3)

        if self.nivel_acesso in ["Admin", "Vendedor"]:
            self.btn_forn = ctk.CTkButton(
                self.sidebar_frame,
                text="🏢 Fornecedores",
                anchor="w",
                fg_color="transparent",
                text_color=("gray10", "gray90"),
                command=lambda: self.show_view("fornecedores"),
            )
            self.btn_forn.pack(fill="x", padx=15, pady=3)

        if self.nivel_acesso in ["Admin", "Vendedor", "Caixa"]:
            self.btn_orcamento = ctk.CTkButton(
                self.sidebar_frame,
                text="💰 Caixa / Venda",
                anchor="w",
                fg_color="transparent",
                text_color=("gray10", "gray90"),
                command=lambda: self.show_view("orcamento"),
            )
            self.btn_orcamento.pack(fill="x", padx=15, pady=3)

            self.btn_placa = ctk.CTkButton(
                self.sidebar_frame,
                text="🚗 Consulta de Placa",
                anchor="w",
                fg_color="transparent",
                text_color=("gray10", "gray90"),
                command=lambda: self.show_view("consulta_placa"),
            )
            self.btn_placa.pack(fill="x", padx=15, pady=3)

        ctk.CTkLabel(self.sidebar_frame, text="").pack(expand=True, fill="both")
        ctk.CTkButton(
            self.sidebar_frame,
            text="💾 Backup de Segurança",
            fg_color="#16A085",
            hover_color="#117A65",
            command=lambda: messagebox.showinfo(
                "Backup", self.auth.realizar_copia_seguranca()[1]
            ),
        ).pack(fill="x", padx=15, pady=5)
        self.cbo_tema = ctk.CTkOptionMenu(
            self.sidebar_frame,
            values=["Dark", "Light", "System"],
            command=ctk.set_appearance_mode,
        )
        self.cbo_tema.pack(fill="x", padx=15, pady=(15, 15))
        self.cbo_tema.set("Dark")
        ctk.CTkLabel(
            self.sidebar_frame,
            text=f"{self.nivel_acesso}: {self.username.upper()}",
            font=ctk.CTkFont(size=11),
            text_color="gray",
        ).pack(pady=(0, 10))
        ctk.CTkButton(
            self.sidebar_frame,
            text="Sair do Sistema",
            fg_color="#E74C3C",
            hover_color="#C0392B",
            text_color="white",
            command=self.on_logout,
        ).pack(fill="x", padx=15, pady=(0, 20))

    def _update_active_button(self, view_name):
        default_bg, active_bg = "transparent", ("#3B8ED0", "#1F6AA5")
        if hasattr(self, "btn_relatorios"):
            self.btn_relatorios.configure(
                fg_color=active_bg if view_name == "relatorios" else default_bg
            )
        if hasattr(self, "btn_vendedores"):
            self.btn_vendedores.configure(
                fg_color=active_bg if view_name == "vendedores" else default_bg
            )
        if hasattr(self, "btn_relatorio_vendas"):
            self.btn_relatorio_vendas.configure(
                fg_color=active_bg if view_name == "relatorio_vendas" else default_bg
            )
        if hasattr(self, "btn_contas"):
            self.btn_contas.configure(
                fg_color=active_bg if view_name == "contas" else default_bg
            )
        if hasattr(self, "btn_chat"):
            self.btn_chat.configure(
                fg_color=active_bg if view_name == "chat_ia" else default_bg
            )
        if hasattr(self, "btn_pecas"):
            self.btn_pecas.configure(
                fg_color=active_bg if view_name == "pecas" else default_bg
            )
        if hasattr(self, "btn_movimentacao"):
            self.btn_movimentacao.configure(
                fg_color=active_bg if view_name == "movimentacao" else default_bg
            )
        if hasattr(self, "btn_clientes"):
            self.btn_clientes.configure(
                fg_color=active_bg if view_name == "clientes" else default_bg
            )
        if hasattr(self, "btn_forn"):
            self.btn_forn.configure(
                fg_color=active_bg if view_name == "fornecedores" else default_bg
            )
        if hasattr(self, "btn_orcamento"):
            self.btn_orcamento.configure(
                fg_color=active_bg if view_name == "orcamento" else default_bg
            )
        if hasattr(self, "btn_placa"):
            self.btn_placa.configure(
                fg_color=active_bg if view_name == "consulta_placa" else default_bg
            )

    def show_view(self, view_name):
        self._update_active_button(view_name)
        self.after(10, lambda: self._carregar_view_efetiva(view_name))

    def _carregar_view_efetiva(self, view_name):
        if self.current_view is not None:
            self.current_view.destroy()
        views = {
            "relatorios": RelatoriosView,
            "vendedores": VendedoresView,
            "relatorio_vendas": RelatorioVendasView,
            "contas": ContasClientesView,
            "pecas": PecasView,
            "movimentacao": MovimentacaoView,
            "clientes": ClientesView,
            "fornecedores": FornecedoresView,
            "orcamento": OrcamentoView,
            "consulta_placa": ConsultaPlacaView,
            "chat_ia": ChatIAView,
        }
        self.current_view = views[view_name](self.content_container)
        self.current_view.pack(fill="both", expand=True)
        
    def iniciar_relogio(self):
        # Vai buscar a data e hora
        agora = datetime.now()
        
        # Formata com a Hora em cima e a Data por baixo
        texto_tempo = agora.strftime("%H:%M:%S\n%d/%m/%Y")
        
        # Atualiza o texto na label
        self.label_relogio.configure(text=texto_tempo)
        
        # Repete a cada segundo
        self.after(1000, self.iniciar_relogio)
            
            # Atualiza o texto na label
        self.label_relogio.configure(text=texto_tempo)
            
