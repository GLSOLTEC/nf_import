"""
Hooks para a app NF Import
"""

app_name = "nf_import"
app_title = "NF Import"
app_publisher = "Manus AI"
app_description = "Importador de Notas Fiscais para ERPNext"
app_icon = "octicon octicon-file-pdf"
app_color = "#3498db"
app_version = "1.0.0"
app_license = "MIT"

# Incluir CSS e JS
app_include_css = [
    "/assets/nf_import/css/nf_import.css"
]

app_include_js = [
    "/assets/nf_import/js/nf_import.js"
]

# Fixtures (DocTypes, etc.)
fixtures = [
    {
        "dt": "DocType",
        "filters": [
            ["name", "in", [
                "NF Import History",
            ]]
        ]
    },
    {
        "dt": "Page",
        "filters": [
            ["name", "in", [
                "nf-import",
            ]]
        ]
    }
]

# Métodos customizados
methods = {
    "nf_import_handler.extract_nf_data": "nf_import_handler.extract_nf_data",
    "nf_import_handler.create_purchase_order_from_nf": "nf_import_handler.create_purchase_order_from_nf",
    "nf_import_handler.get_import_history": "nf_import_handler.get_import_history",
    "nf_import_handler.get_suppliers_list": "nf_import_handler.get_suppliers_list",
}

# Eventos de documento
doc_events = {
    "Purchase Order": {
        "after_insert": "nf_import_handler.on_purchase_order_create",
    }
}

# Permissões
permission = [
    {
        "role": "System Manager",
        "read": 1,
        "write": 1,
        "create": 1,
        "delete": 1,
        "submit": 0,
        "amend": 0,
        "report": 1,
        "export": 1,
    },
    {
        "role": "Buying Manager",
        "read": 1,
        "write": 1,
        "create": 1,
        "delete": 0,
        "submit": 0,
        "amend": 0,
        "report": 1,
        "export": 1,
    },
    {
        "role": "Accounts Manager",
        "read": 1,
        "write": 1,
        "create": 1,
        "delete": 0,
        "submit": 0,
        "amend": 0,
        "report": 1,
        "export": 1,
    }
]

# Dependências
requires_python = "3.8"

# Dependências pip
python_requires = ">=3.8"

# Configurações padrão
default_settings = {
    "nf_import_auto_create_supplier": 1,
    "nf_import_auto_create_po": 0,
    "nf_import_default_company": None,
}

# Rotas customizadas
website_route_rules = [
    {
        "route": "/nf-import",
        "name": "nf-import",
        "page_or_generator": "nf-import",
    }
]

# Scheduler Jobs
scheduler_events = {
    "daily": [
        "nf_import.tasks.cleanup_old_imports",
    ],
    "hourly": [
        "nf_import.tasks.process_pending_imports",
    ]
}

# Inicialização
on_setup = "nf_import.setup.setup"

# Versão mínima do ERPNext
erpnext_version = "16.0"

# Integração com módulos
has_permission = "nf_import.permissions.has_permission"

# Whitelisted methods
whitelisted_methods = [
    "nf_import_handler.extract_nf_data",
    "nf_import_handler.create_purchase_order_from_nf",
    "nf_import_handler.get_import_history",
    "nf_import_handler.get_suppliers_list",
]

# Configurações de segurança
allow_on_submit = []

# Campos customizados
custom_fields = {}

# Relatórios
report_whitelist = [
    "NF Import History Report",
]
