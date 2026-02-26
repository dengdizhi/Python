# 供应商/客户出入库管理软件（Python + SQLite）

这是一个轻量级的命令行出入库系统，适合中小商户快速管理：
- 供应商入库（IN + SUPPLIER）
- 客户出库（OUT + CUSTOMER）
- 自动维护库存
- 历史记录查询（按商品/伙伴筛选）

## 快速开始

```bash
python -m supplier_customer_inventory.inventory --db demo.db move --item 螺丝 --qty 100 --price 0.2 --type IN --partner-type SUPPLIER --partner 五金供应商
python -m supplier_customer_inventory.inventory --db demo.db move --item 螺丝 --qty 30 --price 0.5 --type OUT --partner-type CUSTOMER --partner 装修客户A
python -m supplier_customer_inventory.inventory --db demo.db stock
python -m supplier_customer_inventory.inventory --db demo.db history --limit 20
```

## 功能说明

### 1) 新增出入库记录

```bash
python -m supplier_customer_inventory.inventory --db inventory.db move \
  --item 商品名 --qty 数量 --price 单价 \
  --type IN|OUT --partner-type SUPPLIER|CUSTOMER \
  --partner 伙伴名称 --note 备注
```

### 2) 查看库存

```bash
python -m supplier_customer_inventory.inventory --db inventory.db stock
```

### 3) 查看历史记录

```bash
python -m supplier_customer_inventory.inventory --db inventory.db history --item 螺丝 --partner 客户A --limit 50
```

## 测试

```bash
python -m unittest supplier_customer_inventory.tests.test_inventory
```
