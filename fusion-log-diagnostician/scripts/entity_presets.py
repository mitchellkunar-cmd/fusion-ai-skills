"""Per-entity presets: appendix columns, sort order, source-CSV matching,
and the error-type label used in the summary table.

These were retyped by hand in every cycle config. They belong here instead.
`scaffold_cycle.py` reads them; nothing else should need to.
"""

# Which source extract enriches which entity. Matching is on the CSV's
# basename, case-insensitive, so "Transfer Orders (18)/TransferOrder.csv"
# and "TransferOrder.csv" both resolve.
# Only entities with explicit JOIN_KEYS in parse_collection_log.py are listed:
# a generic shared-column join on the others matches nothing and just costs a
# second parse. Add an entity here only once its join keys are defined there.
SOURCE_CSV = {
    "TRANSFER_ORDERS":  "transferorder.csv",
    "PURCHASE_ORDERS":  "purchaseorderrequisition.csv",
}

# Source extracts worth fingerprinting with compare_extracts.py even though
# they are not joined onto records.
TRACKED_EXTRACTS = {
    "UOM_CONVERSIONS": "uomconversion.csv",
}

# Appendix table definition per entity. `columns` are (header, field) pairs;
# F_-prefixed fields only exist once the entity has been joined to its CSV.
PRESETS = {
    "TRANSFER_ORDERS": {
        "sort": ["_bucket", "F_ITEM_NAME", "ORGANIZATION_CODE", "ORDER_NUMBER"],
        "columns": [
            ("Order #", "ORDER_NUMBER"), ("TO Line", "TO_LINE_NUMBER"),
            ("Ord Type", "FG_ORDER_TYPE"), ("Item Number", "F_ITEM_NAME"),
            ("From Org", "F_FROM_ORGANIZATION_CODE"), ("Recv Org", "ORGANIZATION_CODE"),
            ("Qty", "F_NEW_ORDER_QUANTITY"), ("Need-By", "F_NEED_BY_DATE"),
        ],
        "columns_unjoined": [
            ("Order #", "ORDER_NUMBER"), ("TO Line", "TO_LINE_NUMBER"),
            ("Recv Org", "ORGANIZATION_CODE"),
        ],
        "via": "item, from-org, quantity and need-by resolved via TransferOrder.csv",
        "fallback_rule": "Item not valid/collected in receiving org {ORGANIZATION_CODE}",
    },
    "PURCHASE_ORDERS": {
        "sort": ["ORDER_NUMBER", "PURCH_LINE_NUM"],
        "columns": [
            ("Order #", "ORDER_NUMBER"), ("Purch Ln", "PURCH_LINE_NUM"),
            ("Sched Ln", "SCHEDULE_LINE_NUM"), ("Ord Type", "ORDER_TYPE"),
            ("Org", "ORGANIZATION_CODE"), ("Item Number", "F_ITEM_NAME"),
            ("Supplier", "F_SUPPLIER_NAME"), ("Qty", "F_NEW_ORDER_QUANTITY"),
            ("Req. Delivery", "F_REQUESTED_DELIVERY_DATE"),
        ],
        "columns_unjoined": [
            ("Order #", "ORDER_NUMBER"), ("Purch Ln", "PURCH_LINE_NUM"),
            ("Sched Ln", "SCHEDULE_LINE_NUM"), ("Org", "ORGANIZATION_CODE"),
        ],
        "via": "item, supplier, quantity and delivery date resolved via PurchaseOrderRequisition.csv",
        "fallback_rule": "Item not collected/planning-enabled in org {ORGANIZATION_CODE}",
    },
    "ITEM_COST": {
        "sort": ["ITEM_NAME"],
        "columns": [("Item Number", "ITEM_NAME"), ("Org", "ORGANIZATION_CODE")],
        "label": "duplicate item/org records",
        "note": ("ITEM_COST emits ITEM_NAME and ORGANIZATION_CODE only. "
                 "Each rejection is a repeat of an item/organization already present in the same file."),
        "fallback_rule": ("Duplicate - this item and organization is already present in the same file; "
                          "planning holds one cost record per item and org"),
    },
    "ASSIGNMENTS": {
        "sort": ["ORGANIZATION_CODE", "ITEM_NAME"],
        "columns": [
            ("Assignment Set", "ASSIGNMENT_SET_NAME"), ("Type", "ASSIGNMENT_TYPE"),
            ("Org", "ORGANIZATION_CODE"), ("Item Number", "ITEM_NAME"),
        ],
        "fallback_rule": "SOURCING_RULE_NAME is missing or does not resolve for this assignment entry",
    },
    "SOURCE_ORGS": {
        "sort": ["ORGANIZATION_CODE", "SOURCE_ORGANIZATION_CODE"],
        "columns": [
            ("Sourcing Rule", "SOURCING_RULE_NAME"), ("Org", "ORGANIZATION_CODE"),
            ("Source Org", "SOURCE_ORGANIZATION_CODE"), ("Src Type", "SOURCE_TYPE"),
            ("UOM", "QUANTITY_UOM"), ("Effective", "EFFECTIVE_DATE"),
        ],
        "fallback_rule": ("SOURCE_ORGANIZATION_CODE {SOURCE_ORGANIZATION_CODE} does not resolve "
                          "to a collected organization"),
    },
    "UOM_CONVERSIONS": {
        "sort": ["ITEM_NAME", "UOM_CODE"],
        "columns": [
            ("Item Number", "ITEM_NAME"), ("UOM Code", "UOM_CODE"),
            ("Unit of Measure", "UNIT_OF_MEASURE"), ("Class", "UOM_CLASS"),
            ("Conv. Rate", "CONVERSION_RATE"),
        ],
        "fallback_rule": "UOM code {UOM_CODE} is lowercase; the defined code is case-sensitive",
    },
    "OPERATION_RESOURCES": {
        "sort": ["ASSEMBLY_NAME", "ALTERNATE_ROUTING_DESIGNATOR"],
        "columns": [
            ("Org", "ORGANIZATION_CODE"), ("Assembly", "ASSEMBLY_NAME"),
            ("Op Seq", "OPERATION_SEQ_NUM"), ("Resource", "RESOURCE_CODE"),
            ("Routing", "ALTERNATE_ROUTING_DESIGNATOR"), ("Dept", "DEPARTMENT_CODE"),
        ],
        "fallback_rule": ("SR_INSTANCE_CODE / ORGANIZATION_CODE / OPERATION_SEQ_NUM / ASSEMBLY_NAME "
                          "did not resolve for this routing"),
    },
    "BOMS": {
        "sort": ["ASSEMBLY_NAME"],
        "columns": [
            ("Assembly", "ASSEMBLY_NAME"), ("Org", "ORGANIZATION_CODE"),
            ("Alt BOM", "ALTERNATE_BOM_DESIGNATOR"),
        ],
        "fallback_rule": ("Duplicate - this assembly and organization is already present in the "
                          "same file; planning holds one bill of material per assembly, org and "
                          "alternate designator"),
    },
    "SUPPLIER_SITES": {
        "sort": ["PARTNER_NAME"],
        "columns": [
            ("Supplier", "PARTNER_NAME"), ("Site Code", "TP_SITE_CODE"),
            ("Location", "LOCATION"),
        ],
        "fallback_rule": ("LOCATION does not resolve to a defined supplier-site location; "
                          "it is carrying the supplier name rather than a location code"),
    },
    "WIP_OP_RESOURCE": {
        "sort": ["ORGANIZATION_CODE", "WIP_ENTITY_NAME"],
        "columns": [
            ("Org", "ORGANIZATION_CODE"), ("Work Order", "WIP_ENTITY_NAME"),
            ("Op Seq", "OPERATION_SEQ_NUM"), ("Res Seq", "RESOURCE_SEQ_NUM"),
            ("Resource", "RESOURCE_CODE"), ("Dept", "DEPARTMENT_CODE"),
        ],
        "fallback_rule": ("Work order {WIP_ENTITY_NAME} did not collect, so this operation "
                          "resource has no work order to attach to"),
    },
    "WIP_COMP_DEMANDS": {
        "sort": ["ORGANIZATION_CODE", "WIP_ENTITY_NAME"],
        "columns": [
            ("Org", "ORGANIZATION_CODE"), ("Work Order", "WIP_ENTITY_NAME"),
            ("Op Seq", "OPERATION_SEQ_NUM"), ("Component", "ITEM_NAME"),
        ],
        "fallback_rule": ("Parent WIP supply record (work order {WIP_ENTITY_NAME}) did not collect, "
                          "so this component demand has no supply to attach to"),
    },
    "ITEM_CATSET_CAT_ASSIGNMENT": {
        "sort": ["CATEGORY_SET_NAME", "ITEM_NAME"],
        "columns": [
            ("Category Set", "CATEGORY_SET_NAME"), ("Category", "CATEGORY_NAME"),
            ("Item Number", "ITEM_NAME"), ("Org", "ORGANIZATION_CODE"),
        ],
        "fallback_rule": "Category or item does not resolve for this category-set assignment",
    },
}

# Short label for the error-type summary table, keyed by entity then by a
# distinctive fragment of the Oracle message. First match wins; the entity's
# own fallback is used when nothing matches.
TYPE_LABELS = [
    ("ITEM_COST",           "record already exists",        "Item cost: duplicate item/org sent repeatedly"),
    ("TRANSFER_ORDERS",     "ITEM_NAME and ORGANIZATION",   "TO: item/org combination invalid"),
    ("TRANSFER_ORDERS",     "NEW_ORDER_QUANTITY",           "TO: negative order quantity"),
    ("TRANSFER_ORDERS",     "NEW_SCHEDULE_DATE",            "TO: date beyond planning horizon"),
    ("PURCHASE_ORDERS",     "item isn't collected",         "PO: item not collected"),
    ("ASSIGNMENTS",         "SOURCING_RULE_NAME",           "Assignments: SOURCING_RULE_NAME missing"),
    ("SOURCE_ORGS",         "SOURCE_ORGANIZATION_CODE",     "Source orgs: SOURCE_ORGANIZATION_CODE invalid"),
    ("UOM_CONVERSIONS",     "UOM_CODE/UNIT_OF_MEASURE",     "UOM: lowercase code"),
    ("UOM_CONVERSIONS",     "item isn't collected",         "UOM: item not collected"),
    ("OPERATION_RESOURCES", "SR_INSTANCE_CODE",             "Operation resources: attribute missing"),
    ("WIP_COMP_DEMANDS",    "",                             "WIP component demand: parent supply missing"),
    ("WIP_OP_RESOURCE",     "",                             "WIP operation resource: work order missing"),
    ("SUPPLIER_SITES",      "LOCATION",                     "Supplier sites: LOCATION invalid"),
    ("BOMS",                "record already exists",        "BOM: duplicate assembly/org sent repeatedly"),
]


def preset(entity):
    return PRESETS.get(entity, {})


def columns_for(entity, joined):
    p = preset(entity)
    key = "columns" if joined else ("columns_unjoined" if "columns_unjoined" in p else "columns")
    return [{"header": h, "field": f} for h, f in p.get(key, [])]


def type_label(entity, message):
    for ent, frag, label in TYPE_LABELS:
        if ent == entity and (not frag or frag.lower() in message.lower()):
            return label
    return ("%s: %s" % (entity.replace("_", " ").title(), message.rstrip(".")[:60])).strip()


def csv_basename(entity):
    return SOURCE_CSV.get(entity)
