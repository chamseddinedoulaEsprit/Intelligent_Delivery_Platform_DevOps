import argparse,json
from model_lab import train_demo,train_real
if __name__=='__main__':
 p=argparse.ArgumentParser(description='Explicit local training; demo and real registries are isolated')
 p.add_argument('--demo',action='store_true',help='Synthetic demonstration only');p.add_argument('--idea');p.add_argument('--csv');p.add_argument('--dataset-as-of')
 a=p.parse_args()
 if a.demo and (a.idea or a.csv or a.dataset_as_of):p.error('Choose demo OR idea+csv')
 if a.demo:r=train_demo()
 elif a.idea and a.csv:r=train_real(a.idea,a.csv,a.dataset_as_of)
 else:p.error('Use --demo explicitly, or --idea ID --csv PATH')
 print(json.dumps(r,ensure_ascii=False,indent=2))
