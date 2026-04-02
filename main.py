import time
from placedb import PlaceDB
import argparse
from utils import *

def main():
    parser = argparse.ArgumentParser(description='macro placement')
    parser.add_argument('--dataset',type=str,default='superblue1')
    parser.add_argument('--seed',type=int,default=2023)
    parser.add_argument('--run_time',type=int,default=2)
    parser.add_argument('--init_rounds',type=int,default=5)
    parser.add_argument('--repos_ratio',type=float,default=0.4)
    parser.add_argument('--save_path',type=str,default='CSV/iccad')

    args = parser.parse_args()
    dataset = args.dataset
    seed0 = args.seed
    base_path=args.save_path

    set_seed(seed0)
    placedb = PlaceDB(benchmark=dataset)
    node_id_ls,nodes_num = placedb.topological_sort()
    threshold_curve = [INF for i in range(nodes_num)]

    best_hpwl = INF
    best_placed_macros = {}
    time0=time.time()
    end_time = time0 + args.runtime * 60
    rounds=0

    for i in range(args.init_rounds):
        rounds+=1
        placed_macros, hpwl, minacc_ls = greedy_placer_es(placedb,{},node_id_ls,threshold_curve,guide_pos={})
        
        if hpwl < best_hpwl:
            best_hpwl = hpwl
            best_placed_macros = placed_macros
            verified_hpwl,nets_box = cal_hpwl(placed_macros, placedb)
            print(f'Best_verified_hpwl: {verified_hpwl}')
            threshold_curve = [minacc_ls[i] + best_hpwl * 0.1 if (minacc_ls[i] + best_hpwl * 0.1) < best_hpwl else best_hpwl for i in range(nodes_num)]
            Time = round((time.time() - time0) / 60, 2)
            save_record(base_path, f'{dataset}_seed_{seed0}-hpwl.csv',
                        [best_hpwl, time.time(), Time, rounds])
            save_record(base_path, f'{dataset}_seed_{seed0}-placement.csv', 
                        [best_hpwl, best_placed_macros])
            
        print(f"==Round:{rounds}/{args.init_rounds}==\nhpwl:{hpwl:15g}\tBest HPWL:{best_hpwl:15g}")
    plot_canvas_origin_size(placedb, macro_pos=best_placed_macros, scale_factor=1.0,plot_pins=True,label=f"{int(best_hpwl)}")

    threshold_curve = [best_hpwl for i in range(nodes_num)]
    while time.time()<end_time:
        rounds+=1
        fixed_macros, repos_nodes_id=select_macros(node_id_ls,best_placed_macros,ratio=args.repos_ratio)
        placed_macros, hpwl, _=greedy_placer_es(placedb,fixed_macros,repos_nodes_id,threshold_curve,guide_pos={})

        if hpwl < best_hpwl:
            best_hpwl = hpwl
            best_placed_macros = placed_macros
            verified_hpwl,nets_box = cal_hpwl(placed_macros, placedb)
            print(f'Best_verified_hpwl: {verified_hpwl}')
            threshold_curve = [best_hpwl for i in range(nodes_num)]
            Time = round((time.time() - time0) / 60, 2)
            save_record(base_path, f'{dataset}_seed_{seed0}-hpwl.csv',
                        [best_hpwl, time.time(), Time, rounds])
            save_record(base_path, f'{dataset}_seed_{seed0}-placement.csv', 
                        [best_hpwl, best_placed_macros])
        print(f"==Round:{rounds}==\nhpwl:{hpwl:20g}\tBest HPWL:{best_hpwl:20g}")

    total_time = (time.time() - time0) / 60
    plot_canvas_origin_size(placedb, macro_pos=best_placed_macros, scale_factor=1.0,plot_pins=True,label=f"{int(best_hpwl)}")
    hpwl0, congestion0, regularity0 = comp_res(best_placed_macros, placedb)
    print(f"**********Best HPWL:{best_hpwl}***************")
    formatted_tuple = (float(hpwl0), float(congestion0), float(regularity0))
    save_record(base_path, f'{dataset}_seed_{seed0}-hpwl.csv', [best_hpwl, time.time(), total_time, rounds,formatted_tuple])
    placedb.save_pl_or_def(best_placed_macros)

main()

