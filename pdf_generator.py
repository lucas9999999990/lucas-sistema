import os
import tempfile
import webbrowser
from datetime import datetime
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

class PDFGenerator:
    
    @staticmethod
    def _abrir_pdf_na_tela(filepath):
        """Método interno otimizado para forçar o Windows a abrir o PDF na tela"""
        try:
            if os.name == 'nt':
                os.startfile(filepath)
            else:
                webbrowser.open(os.path.abspath(filepath))
        except Exception:
            os.system(f'start "" "{filepath}"')

    @staticmethod
    def gerar_orcamento(cli_info, itens, total, vendedor="Atendente", filename="orcamento.pdf"):
        temp_dir = tempfile.gettempdir()
        filepath = os.path.join(temp_dir, filename)

        doc = SimpleDocTemplate(filepath, pagesize=letter, rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=30)
        elements = []
        styles = getSampleStyleSheet()

        style_title = ParagraphStyle('TitleStyle', parent=styles['Heading1'], fontSize=16, leading=18, fontName="Helvetica-Bold", alignment=1)
        style_header = ParagraphStyle('HeaderStyle', parent=styles['Normal'], fontSize=9, leading=11, fontName="Helvetica")
        style_cell = ParagraphStyle('TableCell', parent=styles['Normal'], fontSize=9, leading=11, fontName="Helvetica")
        style_cell_bold = ParagraphStyle('TableCellB', parent=styles['Normal'], fontSize=9, leading=11, fontName="Helvetica-Bold")

        header_data = [
            [
                Paragraph("<b>MINAS AUTO PEÇAS</b><br/>Guará - Brasília/DF<br/>Tel: (61) 3201-1333", style_header),
                Paragraph("<b>ORÇAMENTO DE VENDA</b>", style_title),
                Paragraph(f"<b>Vendedor:</b> {vendedor.upper()}", style_header)
            ]
        ]
        t_header = Table(header_data, colWidths=[200, 200, 150])
        t_header.setStyle(TableStyle([('VALIGN', (0,0), (-1,-1), 'MIDDLE'), ('LINEBELOW', (0,0), (-1,-1), 1, colors.HexColor("#34495E"))]))
        elements.append(t_header)
        elements.append(Spacer(1, 15))

        veiculo_txt = cli_info.get('veiculo', 'N/A')
        cli_data = [
            [
                Paragraph(f"<b>Cliente:</b> {cli_info.get('nome', 'Consumidor Final')}", style_header),
                Paragraph(f"<b>CPF/CNPJ:</b> {cli_info.get('cpf', 'N/A')}", style_header),
                Paragraph(f"<b>Telefone:</b> {cli_info.get('telefone', 'N/A')}", style_header)
            ],
            [
                Paragraph(f"<b>Veículo / Obs:</b> {veiculo_txt}", style_header),
                Paragraph("", style_header),
                Paragraph("", style_header)
            ]
        ]
        t_cli = Table(cli_data, colWidths=[250, 150, 150])
        elements.append(t_cli)
        elements.append(Spacer(1, 15))

        table_data = [[
            Paragraph("<b>Código</b>", style_cell_bold),
            Paragraph("<b>Descrição do Produto</b>", style_cell_bold),
            Paragraph("<b>Qtd</b>", style_cell_bold),
            Paragraph("<b>Preço Unit. (R$)</b>", style_cell_bold),
            Paragraph("<b>Subtotal (R$)</b>", style_cell_bold)
        ]]

        for item in itens:
            table_data.append([
                Paragraph(str(item.get('codigo', '-')), style_cell),
                Paragraph(str(item.get('nome', item.get('descricao', '-'))), style_cell),
                Paragraph(str(item.get('qtd', 1)), style_cell),
                Paragraph(f"{item.get('preco', 0.0):.2f}", style_cell),
                Paragraph(f"{item.get('subtotal', 0.0):.2f}", style_cell)
            ])

        t_itens = Table(table_data, colWidths=[80, 260, 50, 80, 80])
        t_itens.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#34495E")),
            ('TEXTCOLOR', (0,0), (-1,0), colors.white),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#BDC3C7")),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ]))
        elements.append(t_itens)
        elements.append(Spacer(1, 15))

        total_p = Paragraph(f"<b>TOTAL GERAL: R$ {total:.2f}</b>", ParagraphStyle('Tot', parent=style_title, alignment=2, fontSize=12))
        elements.append(total_p)

        doc.build(elements)
        PDFGenerator._abrir_pdf_na_tela(filepath)

    @staticmethod
    def gerar_requisicao(cli_info, itens, total, vendedor="Atendente", num_req="0001", filename="requisicao.pdf"):
        temp_dir = tempfile.gettempdir()
        filepath = os.path.join(temp_dir, f"requisicao_{num_req}.pdf")

        doc = SimpleDocTemplate(filepath, pagesize=letter, rightMargin=25, leftMargin=25, topMargin=15, bottomMargin=15)
        elements = []
        styles = getSampleStyleSheet()

        style_title = ParagraphStyle('TitleStyle', parent=styles['Heading2'], fontSize=12, leading=14, fontName="Helvetica-Bold", alignment=1)
        style_header = ParagraphStyle('HeaderStyle', parent=styles['Normal'], fontSize=9, leading=11, fontName="Helvetica")
        style_cell = ParagraphStyle('TableCell', parent=styles['Normal'], fontSize=9, leading=12, fontName="Helvetica")
        style_cell_bold = ParagraphStyle('TableCellB', parent=styles['Normal'], fontSize=9, leading=12, fontName="Helvetica-Bold")

        def criar_via(nome_via):
            via_elements = []
            header_data = [
                [
                    Paragraph("<b>MINAS AUTO PEÇAS</b><br/>Guará - Brasília/DF<br/>Tel: (61) 3201-1333", style_header),
                    Paragraph(f"<b>REQUISIÇÃO DE BALCÃO</b><br/>Nº: <b>#{num_req}</b><br/>Via: {nome_via}", style_title),
                    Paragraph(f"<b>Vendedor:</b> {vendedor.upper()}", style_header)
                ]
            ]
            t_header = Table(header_data, colWidths=[180, 200, 180])
            t_header.setStyle(TableStyle([('VALIGN', (0,0), (-1,-1), 'MIDDLE'), ('LINEBELOW', (0,0), (-1,-1), 1, colors.HexColor("#34495E"))]))
            via_elements.append(t_header)
            via_elements.append(Spacer(1, 8))

            veiculo_txt = cli_info.get('veiculo', 'N/A')
            cli_data = [
                [
                    Paragraph(f"<b>Cliente:</b> {cli_info.get('nome', 'Consumidor Final')}", style_header),
                    Paragraph(f"<b>CPF/CNPJ:</b> {cli_info.get('cpf', 'N/A')}", style_header),
                    Paragraph(f"<b>Tel:</b> {cli_info.get('telefone', 'N/A')}", style_header)
                ],
                [
                    Paragraph(f"<b>Veículo / Obs:</b> {veiculo_txt}", style_header),
                    Paragraph("", style_header),
                    Paragraph("", style_header)
                ]
            ]
            t_cli = Table(cli_data, colWidths=[260, 150, 150])
            via_elements.append(t_cli)
            via_elements.append(Spacer(1, 8))

            table_data = [[
                Paragraph("<b>Cód</b>", style_cell_bold),
                Paragraph("<b>Descrição do Produto</b>", style_cell_bold),
                Paragraph("<b>Qtd</b>", style_cell_bold),
                Paragraph("<b>P. Unit (R$)</b>", style_cell_bold),
                Paragraph("<b>Subtotal (R$)</b>", style_cell_bold)
            ]]

            for item in itens:
                table_data.append([
                    Paragraph(str(item.get('codigo', '-')), style_cell),
                    Paragraph(str(item.get('nome', item.get('descricao', '-'))), style_cell),
                    Paragraph(str(item.get('qtd', 1)), style_cell),
                    Paragraph(f"{item.get('preco', 0.0):.2f}", style_cell),
                    Paragraph(f"{item.get('subtotal', 0.0):.2f}", style_cell)
                ])

            t_itens = Table(table_data, colWidths=[60, 280, 50, 80, 90])
            t_itens.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#EAEDED")),
                ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#BDC3C7")),
                ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
                ('TOPPADDING', (0,0), (-1,-1), 4),
                ('BOTTOMPADDING', (0,0), (-1,-1), 4),
            ]))
            via_elements.append(t_itens)
            via_elements.append(Spacer(1, 15))

            rodape_data = [
                [
                    Paragraph("__________________________________________<br/>Assinatura do Cliente / Retirada", style_header),
                    Paragraph(f"<b>TOTAL DA REQUISIÇÃO: R$ {total:.2f}</b>", ParagraphStyle('Tot', parent=style_title, alignment=2, fontSize=11))
                ]
            ]
            t_rodape = Table(rodape_data, colWidths=[350, 210])
            t_rodape.setStyle(TableStyle([('VALIGN', (0,0), (-1,-1), 'BOTTOM')]))
            via_elements.append(t_rodape)
            return via_elements

        elements.extend(criar_via("1ª VIA - CLIENTE"))
        elements.append(Spacer(1, 20))
        elements.append(HRFlowable(width="100%", thickness=1, color=colors.gray, spaceAfter=20, spaceBefore=5, hAlign='CENTER', vAlign='BOTTOM', dash=[4, 4]))
        elements.extend(criar_via("2ª VIA - BALCÃO / ESTOQUE"))

        doc.build(elements)
        PDFGenerator._abrir_pdf_na_tela(filepath)

    @staticmethod
    def gerar_cupom_termico(cli_info, itens, total, vendedor="Atendente", num_req="0001", filename="cupom.pdf"):
        """Gera um cupom térmico otimizado para bobina de 80mm e abre na tela"""
        temp_dir = tempfile.gettempdir()
        filepath = os.path.join(temp_dir, f"cupom_{num_req}.pdf")

        # Largura de 80mm = ~226 pontos, margens estreitas de 10 pontos
        doc = SimpleDocTemplate(filepath, pagesize=(226.77, 841.89), rightMargin=10, leftMargin=10, topMargin=10, bottomMargin=10)
        elements = []
        styles = getSampleStyleSheet()

        style_center = ParagraphStyle('CupomCenter', parent=styles['Normal'], fontSize=8, leading=10, fontName="Helvetica", alignment=1)
        style_bold_center = ParagraphStyle('CupomBoldCenter', parent=styles['Normal'], fontSize=9, leading=11, fontName="Helvetica-Bold", alignment=1)
        style_item = ParagraphStyle('CupomItem', parent=styles['Normal'], fontSize=8, leading=10, fontName="Helvetica")
        style_total = ParagraphStyle('CupomTotal', parent=styles['Normal'], fontSize=10, leading=12, fontName="Helvetica-Bold", alignment=2)

        elements.append(Paragraph("<b>MINAS AUTO PEÇAS</b>", style_bold_center))
        elements.append(Paragraph("Guará - Brasília/DF<br/>Tel: (61) 3201-1333", style_center))
        elements.append(Spacer(1, 5))
        elements.append(Paragraph(f"<b>CUPOM DE VENDA #{num_req}</b>", style_bold_center))
        elements.append(Paragraph(f"Data: {datetime.now().strftime('%d/%m/%Y %H:%M')}", style_center))
        elements.append(Paragraph(f"Vendedor: {vendedor.upper()}", style_center))
        elements.append(Paragraph(f"Cliente: {cli_info.get('nome', 'Consumidor Final')}", style_center))
        elements.append(Spacer(1, 5))
        elements.append(Paragraph("-" * 42, style_center))

        table_data = [[
            Paragraph("<b>Qtd/Produto</b>", style_item),
            Paragraph("<b>Subtotal</b>", style_item)
        ]]

        for item in itens:
            desc = str(item.get('nome', item.get('descricao', '-')))
            qtd = item.get('qtd', 1)
            sub = item.get('subtotal', 0.0)
            table_data.append([
                Paragraph(f"{qtd}x {desc} ({item.get('codigo', '-')})", style_item),
                Paragraph(f"R$ {sub:.2f}", style_item)
            ])

        t_cupom = Table(table_data, colWidths=[150, 56])
        t_cupom.setStyle(TableStyle([
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('BOTTOMPADDING', (0,0), (-1,-1), 3),
        ]))
        elements.append(t_cupom)
        elements.append(Paragraph("-" * 42, style_center))
        elements.append(Spacer(1, 5))
        elements.append(Paragraph(f"TOTAL: R$ {total:.2f}", style_total))
        elements.append(Spacer(1, 10))
        elements.append(Paragraph("Obrigado pela preferência!<br/>Volte sempre!", style_center))

        doc.build(elements)
        PDFGenerator._abrir_pdf_na_tela(filepath)

    @staticmethod
    def gerar_extrato_quinzenal(nome_cliente, reqs_pendentes, total_acumulado):
        temp_dir = tempfile.gettempdir()
        filepath = os.path.join(temp_dir, f"extrato_quinzenal_{nome_cliente.replace(' ', '_')}.pdf")

        doc = SimpleDocTemplate(filepath, pagesize=letter, rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=30)
        elements = []
        styles = getSampleStyleSheet()

        style_title = ParagraphStyle('TitleStyle', parent=styles['Heading1'], fontSize=16, leading=18, fontName="Helvetica-Bold", alignment=1)
        style_header = ParagraphStyle('HeaderStyle', parent=styles['Normal'], fontSize=10, leading=12, fontName="Helvetica")
        style_cell = ParagraphStyle('TableCell', parent=styles['Normal'], fontSize=9, leading=11, fontName="Helvetica")
        style_cell_bold = ParagraphStyle('TableCellB', parent=styles['Normal'], fontSize=9, leading=11, fontName="Helvetica-Bold")

        header_data = [
            [
                Paragraph("<b>MINAS AUTO PEÇAS</b><br/>Guará - Brasília/DF<br/>Tel: (61) 3201-1333", style_header),
                Paragraph("<b>EXTRATO DE FECHAMENTO QUINZENAL</b>", style_title),
                Paragraph(f"<b>Data:</b> {datetime.now().strftime('%d/%m/%Y')}", style_header)
            ]
        ]
        t_header = Table(header_data, colWidths=[180, 230, 140])
        t_header.setStyle(TableStyle([('VALIGN', (0,0), (-1,-1), 'MIDDLE'), ('LINEBELOW', (0,0), (-1,-1), 1, colors.HexColor("#34495E"))]))
        elements.append(t_header)
        elements.append(Spacer(1, 15))

        elements.append(Paragraph(f"<b>Cliente / Oficina:</b> {nome_cliente.upper()}", style_header))
        elements.append(Spacer(1, 10))

        table_data = [[
            Paragraph("<b>Req. Nº</b>", style_cell_bold),
            Paragraph("<b>Data/Hora</b>", style_cell_bold),
            Paragraph("<b>Veículo / Observação</b>", style_cell_bold),
            Paragraph("<b>Vendedor</b>", style_cell_bold),
            Paragraph("<b>Valor (R$)</b>", style_cell_bold)
        ]]

        for r in reqs_pendentes:
            table_data.append([
                Paragraph(f"#{r[0]}", style_cell),
                Paragraph(str(r[1]), style_cell),
                Paragraph(str(r[3]) if r[3] else "-", style_cell),
                Paragraph(str(r[6]).upper(), style_cell),
                Paragraph(f"R$ {r[4]:.2f}", style_cell)
            ])

        t_itens = Table(table_data, colWidths=[60, 110, 200, 90, 90])
        t_itens.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#2C3E50")),
            ('TEXTCOLOR', (0,0), (-1,0), colors.white),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#BDC3C7")),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ]))
        elements.append(t_itens)
        elements.append(Spacer(1, 15))

        elements.append(Paragraph(f"<b>TOTAL A PAGAR NA QUINZENA: R$ {total_acumulado:.2f}</b>", ParagraphStyle('Tot', parent=style_title, alignment=2, fontSize=13)))

        doc.build(elements)
        PDFGenerator._abrir_pdf_na_tela(filepath)