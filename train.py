import argparse
from model_lab import train_all,train_from_csv

if __name__=='__main__':
    parser=argparse.ArgumentParser(description='Entraîne les baselines locales des agents Delivery Platform')
    parser.add_argument('--csv',help='CSV réel normalisé avec les colonnes features et labels documentées')
    parser.add_argument('--seed',type=int,default=34,help='Graine de démonstration si --csv absent')
    args=parser.parse_args()
    results=train_from_csv(args.csv) if args.csv else train_all(args.seed)
    for row in results: print(row)
    if args.csv:
        print('\nLes objectifs needs_labels / needs_more_labels n’ont pas été entraînés; ajoute des étiquettes vérifiées.')
    else:
        print('\nBaselines apprises sur données synthétiques. Elles ne reflètent pas vos propres pipelines.')
