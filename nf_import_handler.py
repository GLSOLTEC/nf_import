"""
Manipulador de importação de notas fiscais para ERPNext.
Integra-se com a página customizada para processar uploads.
"""

import frappe
from frappe import _
import json
import base64
from datetime import datetime
import sys
import os

# Adicionar caminho do script de extração
sys.path.insert(0, os.path.dirname(__file__))

try:
    from erpnext_nf_import_v2 import NotaFiscalExtractor, ERPNextIntegration
except ImportError:
    frappe.log_error("Módulo erpnext_nf_import_v2 não encontrado")


@frappe.whitelist()
def extract_nf_data(file_content, file_name):
    """
    Extrai dados de um arquivo PDF de nota fiscal.
    
    Args:
        file_content: Conteúdo do arquivo em base64
        file_name: Nome do arquivo
        
    Returns:
        Dicionário com dados extraídos
    """
    try:
        # Decodificar arquivo
        file_data = base64.b64decode(file_content.split(',')[1] if ',' in file_content else file_content)
        
        # Salvar temporariamente
        temp_path = f"/tmp/{file_name}"
        with open(temp_path, 'wb') as f:
            f.write(file_data)
        
        # Extrair dados
        extractor = NotaFiscalExtractor()
        nf_data = extractor.extract_from_pdf(temp_path)
        
        # Limpar arquivo temporário
        os.remove(temp_path)
        
        if not nf_data:
            return {
                "success": False,
                "message": "Não foi possível extrair dados do arquivo"
            }
        
        return {
            "success": True,
            "data": nf_data,
            "file_name": file_name
        }
        
    except Exception as e:
        frappe.log_error(f"Erro ao extrair dados: {str(e)}")
        return {
            "success": False,
            "message": f"Erro ao processar arquivo: {str(e)}"
        }


@frappe.whitelist()
def create_purchase_order_from_nf(nf_data, supplier_name=None):
    """
    Cria um Pedido de Compra a partir dos dados da nota fiscal.
    
    Args:
        nf_data: Dados extraídos da nota fiscal (JSON string)
        supplier_name: Nome do fornecedor (opcional)
        
    Returns:
        Dicionário com resultado da criação
    """
    try:
        # Converter JSON se necessário
        if isinstance(nf_data, str):
            nf_data = json.loads(nf_data)
        
        # Obter ou criar fornecedor
        if not supplier_name:
            cnpj = nf_data.get("fornecedor", {}).get("cnpj", "")
            if not cnpj:
                return {
                    "success": False,
                    "message": "CNPJ do fornecedor não encontrado"
                }
            
            # Buscar fornecedor existente
            suppliers = frappe.get_list("Supplier", 
                filters={"tax_id": cnpj}, 
                fields=["name"])
            
            if suppliers:
                supplier_name = suppliers[0].name
            else:
                # Criar novo fornecedor
                supplier_name = create_supplier_from_nf(nf_data)
                if not supplier_name:
                    return {
                        "success": False,
                        "message": "Falha ao criar fornecedor"
                    }
        
        # Preparar itens
        items = []
        for item in nf_data.get("itens", []):
            items.append({
                "item_code": item.get("codigo", ""),
                "item_name": item.get("descricao", ""),
                "description": item.get("descricao", ""),
                "qty": item.get("quantidade", 1),
                "uom": map_uom(item.get("unidade", "UN")),
                "rate": item.get("valor_unitario", 0),
                "amount": item.get("valor_total", 0)
            })
        
        # Converter data
        data_emissao = nf_data.get("datas", {}).get("emissao", "")
        if data_emissao:
            data_obj = datetime.strptime(data_emissao, "%d/%m/%Y")
            data_emissao = data_obj.strftime("%Y-%m-%d")
        else:
            data_emissao = datetime.now().strftime("%Y-%m-%d")
        
        # Obter empresa padrão
        company = frappe.defaults.get_user_default("company") or frappe.db.get_value("Company", {"is_group": 0}, "name")
        
        # Criar Pedido de Compra
        po = frappe.get_doc({
            "doctype": "Purchase Order",
            "supplier": supplier_name,
            "transaction_date": data_emissao,
            "delivery_date": data_emissao,
            "items": items,
            "currency": "BRL",
            "company": company
        })
        
        po.insert(ignore_permissions=True)
        frappe.db.commit()
        
        # Registrar no histórico
        save_import_history(
            file_name="",
            file_type=nf_data.get("tipo", ""),
            status="Sucesso",
            supplier_cnpj=nf_data.get("fornecedor", {}).get("cnpj", ""),
            supplier_name=supplier_name,
            purchase_order=po.name,
            total_items=len(items),
            total_value=nf_data.get("totais", {}).get("valor_total", 0)
        )
        
        return {
            "success": True,
            "message": f"Pedido de Compra criado: {po.name}",
            "purchase_order": po.name
        }
        
    except Exception as e:
        frappe.log_error(f"Erro ao criar PO: {str(e)}")
        return {
            "success": False,
            "message": f"Erro ao criar Pedido de Compra: {str(e)}"
        }


def create_supplier_from_nf(nf_data):
    """Cria um novo fornecedor a partir dos dados da NF."""
    try:
        supplier_data = nf_data.get("fornecedor", {})
        
        supplier = frappe.get_doc({
            "doctype": "Supplier",
            "supplier_name": supplier_data.get("nome", "Fornecedor"),
            "tax_id": supplier_data.get("cnpj", ""),
            "address_line1": supplier_data.get("endereco", ""),
            "city": supplier_data.get("cidade", ""),
            "state": supplier_data.get("estado", ""),
            "country": "Brazil",
            "supplier_type": "Local"
        })
        
        supplier.insert(ignore_permissions=True)
        frappe.db.commit()
        
        return supplier.name
        
    except Exception as e:
        frappe.log_error(f"Erro ao criar fornecedor: {str(e)}")
        return None


def map_uom(uom):
    """Mapeia unidades de medida."""
    mapping = {
        "MT": "m",
        "UN": "Nos",
        "KG": "kg",
        "L": "l",
        "M": "m",
        "CX": "Box"
    }
    return mapping.get(uom, "Nos")


def save_import_history(file_name, file_type, status, supplier_cnpj="", 
                       supplier_name="", purchase_order="", total_items=0, 
                       total_value=0, error_message=""):
    """Salva registro no histórico de importações."""
    try:
        history = frappe.get_doc({
            "doctype": "NF Import History",
            "import_date": datetime.now(),
            "file_name": file_name,
            "file_type": file_type,
            "status": status,
            "supplier_cnpj": supplier_cnpj,
            "supplier_name": supplier_name,
            "purchase_order": purchase_order,
            "total_items": total_items,
            "total_value": total_value,
            "error_message": error_message
        })
        
        history.insert(ignore_permissions=True)
        frappe.db.commit()
        
    except Exception as e:
        frappe.log_error(f"Erro ao salvar histórico: {str(e)}")


@frappe.whitelist()
def get_import_history(limit=50):
    """Retorna o histórico de importações."""
    try:
        history = frappe.get_list(
            "NF Import History",
            fields=["name", "import_date", "file_name", "file_type", "status", 
                   "supplier_name", "purchase_order", "total_items", "total_value"],
            order_by="import_date desc",
            limit_page_length=limit
        )
        
        return {
            "success": True,
            "data": history
        }
        
    except Exception as e:
        frappe.log_error(f"Erro ao obter histórico: {str(e)}")
        return {
            "success": False,
            "message": f"Erro ao obter histórico: {str(e)}"
        }


@frappe.whitelist()
def get_suppliers_list():
    """Retorna lista de fornecedores para seleção."""
    try:
        suppliers = frappe.get_list(
            "Supplier",
            fields=["name", "supplier_name", "tax_id"],
            limit_page_length=500
        )
        
        return {
            "success": True,
            "data": suppliers
        }
        
    except Exception as e:
        frappe.log_error(f"Erro ao obter fornecedores: {str(e)}")
        return {
            "success": False,
            "message": f"Erro ao obter fornecedores: {str(e)}"
        }
