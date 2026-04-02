#!/usr/bin/env python
import pandas as pd

df_ref = pd.read_excel(r'D:\workspace\竣工图\竣工图\竣工工程量清单汇总.xlsx', header=None)

print('=== 参考文件来源PDF ===')
for i in range(4, 15):
    row = df_ref.iloc[i].values
    if len(row) > 11:
        print('Row {}: 清单={}, 来源PDF={}'.format(i, row[3], row[11]))
    else:
        print('Row {}: 清单={}, 来源PDF=无'.format(i, row[3]))
