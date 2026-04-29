"""
Setup inicial da app NF Import
"""

import frappe
from frappe.utils import now


def setup():
    """Executado quando a app é instalada."""
    
    # Criar configurações padrão
    setup_settings()
    
    # Criar permissões
    setup_permissions()
    
    # Criar página customizada
    setup_page()
    
    # Criar doctype
    setup_doctype()
    
    print("Setup da app NF Import concluído!")


def setup_settings():
    """Cria configurações padrão."""
    try:
        # Verificar se já existe
        if frappe.db.exists("NF Import Settings"):
            return
        
        settings = frappe.get_doc({
            "doctype": "NF Import Settings",
            "auto_create_supplier": 1,
            "auto_create_po": 0,
            "default_company": frappe.db.get_value("Company", {"is_group": 0}, "name"),
            "log_imports": 1,
            "max_file_size": 10,  # MB
        })
        
        settings.insert(ignore_permissions=True)
        frappe.db.commit()
        
        print("✓ Configurações criadas")
        
    except Exception as e:
        print(f"✗ Erro ao criar configurações: {str(e)}")


def setup_permissions():
    """Configura permissões para a app."""
    try:
        # Adicionar permissão para System Manager
        if not frappe.db.exists("DocPerm", {
            "parent": "NF Import History",
            "role": "System Manager"
        }):
            frappe.get_doc({
                "doctype": "DocPerm",
                "parent": "NF Import History",
                "parenttype": "DocType",
                "parentfield": "permissions",
                "role": "System Manager",
                "read": 1,
                "write": 1,
                "create": 1,
                "delete": 1,
                "submit": 0,
                "report": 1,
                "export": 1,
            }).insert(ignore_permissions=True)
        
        # Adicionar permissão para Buying Manager
        if not frappe.db.exists("DocPerm", {
            "parent": "NF Import History",
            "role": "Buying Manager"
        }):
            frappe.get_doc({
                "doctype": "DocPerm",
                "parent": "NF Import History",
                "parenttype": "DocType",
                "parentfield": "permissions",
                "role": "Buying Manager",
                "read": 1,
                "write": 1,
                "create": 1,
                "delete": 0,
                "submit": 0,
                "report": 1,
                "export": 1,
            }).insert(ignore_permissions=True)
        
        frappe.db.commit()
        print("✓ Permissões configuradas")
        
    except Exception as e:
        print(f"✗ Erro ao configurar permissões: {str(e)}")


def setup_page():
    """Cria página customizada."""
    try:
        if frappe.db.exists("Page", "nf-import"):
            return
        
        page = frappe.get_doc({
            "doctype": "Page",
            "page_name": "nf-import",
            "title": "Importador de Notas Fiscais",
            "module": "Buying",
            "content": get_page_content(),
            "standard": 0,
        })
        
        page.insert(ignore_permissions=True)
        frappe.db.commit()
        
        print("✓ Página customizada criada")
        
    except Exception as e:
        print(f"✗ Erro ao criar página: {str(e)}")


def setup_doctype():
    """Cria doctype NF Import History."""
    try:
        if frappe.db.exists("DocType", "NF Import History"):
            return
        
        # Doctype será criado via fixture
        print("✓ Doctype será criado via fixture")
        
    except Exception as e:
        print(f"✗ Erro ao criar doctype: {str(e)}")


def get_page_content():
    """Retorna conteúdo da página."""
    return """
    <div class="container mt-5">
        <h1>Importador de Notas Fiscais</h1>
        <p>Página de importação de notas fiscais para ERPNext.</p>
        <div id="nf-import-app"></div>
    </div>
    
    <script>
        // Conteúdo da página será carregado via JavaScript
        frappe.ready(function() {
            console.log("Página de importação carregada");
        });
    </script>
    """


def cleanup_old_imports():
    """Remove importações antigas (mais de 90 dias)."""
    try:
        from datetime import datetime, timedelta
        
        cutoff_date = datetime.now() - timedelta(days=90)
        
        frappe.db.delete("NF Import History", {
            "import_date": ["<", cutoff_date]
        })
        
        frappe.db.commit()
        print(f"✓ Importações antigas removidas (antes de {cutoff_date})")
        
    except Exception as e:
        print(f"✗ Erro ao limpar importações antigas: {str(e)}")


def process_pending_imports():
    """Processa importações pendentes."""
    try:
        pending = frappe.get_list("NF Import History", {
            "status": "Pendente"
        })
        
        if pending:
            print(f"✓ {len(pending)} importações pendentes encontradas")
        
    except Exception as e:
        print(f"✗ Erro ao processar importações pendentes: {str(e)}")


if __name__ == "__main__":
    setup()
