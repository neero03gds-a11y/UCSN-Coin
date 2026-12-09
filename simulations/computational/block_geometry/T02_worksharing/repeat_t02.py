#!/usr/bin/env python3
import csv
from concurrent.futures import ProcessPoolExecutor
from t02_worksharing import run

def main():
    cases=[(301,'fcc','near','hotspot_small'),(302,'fcc','remote','hotspot_large'),(303,'regional_free','remote','hotspot_large'),(303,'free','near','balanced_small')]
    with ProcessPoolExecutor(max_workers=4) as e: rows=list(e.map(run,*zip(*cases)))
    with open('repeat.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
if __name__=='__main__':main()
