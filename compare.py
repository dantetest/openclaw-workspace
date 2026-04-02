#!/usr/bin/env python
# -*- coding: utf-8 -*-
import pandas as pd

df_my = pd.read_excel(r'D:\workspace\竣工图\竣工图\玉米竣工工程量清单.xlsx', sheet_name='竣工工程量清单')
df_ref = pd.read_excel(r'D:\workspace\竣工图\竣工图\竣工工程量清单汇总.xlsx', header=None)

# 构建参考数据字典
ref_dict = {}
for i in range(4, 44):
    row = df_ref.iloc[i]
    if pd.notna(row[3]) and str(row[3]).strip():
        bill = str(row[3])
        ref_dict[bill] = {
            '工程名称': str(row[4]) if pd.notna(row[4]) else '',
            '单位': str(row[5]) if pd.notna(row[5]) else '',
            '合同工程量': row[6] if pd.notna(row[6]) else None,
            '单价': row[7] if pd.notna(row[7]) else None
        }

print('=== 数据差异对比 ===')
diffs = []
for _, my_row in df_my.iterrows():
    bill = str(my_row['清单编号'])
    if bill in ref_dict:
        ref = ref_dict[bill]
        issues = []
        # 检查工程名称
        if str(my_row['工程名称']) != ref['工程名称']:
            issues.append('名称: "{}" != "{}"'.format(my_row['工程名称'], ref['工程名称']))
        # 检查单位
        if str(my_row['单位']) != ref['单位']:
            issues.append('单位: "{}" != "{}"'.format(my_row['单位'], ref['单位']))
        # 检查合同工程量
        my_qty = my_row['合同工程量']
        ref_qty = ref['合同工程量']
        if pd.notna(my_qty) and pd.notna(ref_qty):
            if abs(float(my_qty) - float(ref_qty)) > 0.01:
                issues.append('合同工程量: {} != {}'.format(my_qty, ref_qty))
        # 检查单价
        my_price = my_row['单价(元)']
        ref_price = ref['单价']
        if pd.notna(my_price) and pd.notna(ref_price):
            if abs(float(my_price) - float(ref_price)) > 0.01:
                issues.append('单价: {} != {}'.format(my_price, ref_price))
        
        if issues:
            diffs.append((bill, issues))

print('差异项:')
for bill, issues in diffs:
    print('  {}: {}'.format(bill, ' | '.join(issues)))

print('\n总计: {} 项有差异'.format(len(diffs)))
print('总项数: {}'.format(len(df_my)))

# 如果没有差异
if not diffs:
    print('\n所有数据完全一致！')
