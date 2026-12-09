#!/usr/bin/env python3
import csv
from experiment import job
from concurrent.futures import ProcessPoolExecutor

def main():
    args=[('3D_multi','shift',91,'adaptive8'),('3D_multi2','stress',92,'adaptive8')]
    with ProcessPoolExecutor(max_workers=2) as p,open('repeat_results.csv','w',newline='') as f:
        w=None
        for r in p.map(job,args):
            if w is None:w=csv.DictWriter(f,fieldnames=list(r));w.writeheader()
            w.writerow(r)
if __name__=='__main__':main()
