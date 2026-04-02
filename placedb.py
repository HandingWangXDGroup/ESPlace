import datetime
import math
import os
from itertools import combinations
from read_benchmark.read_aux import read_benchmark as read_aux
from read_benchmark.read_def import read_benchmark as read_def
from utils import INF



def get_node_to_net_dict(node_info, net_info):
    node_to_net_dict = {}
    for node_name in node_info:
        node_to_net_dict[node_name] = set()
    for net_name in net_info:
        for node_name in net_info[net_name]["nodes"]:
            node_to_net_dict[node_name].add(net_name)
    return node_to_net_dict

class PlaceDB():
    def __init__(self,benchmark):

        self.benchmark = benchmark
        if  benchmark in ['adaptec1','adaptec2','adaptec3','adaptec4','bigblue1','bigblue2','bigblue3','bigblue4']:
            benchmark_path = f'benchmarks/ispd2005/'+benchmark
            self.n_grid_x=224
            self.n_grid_y=224
            benchmark_info = read_aux(design_name=benchmark, benchmark_path=benchmark_path, n_macro=INF)
        elif benchmark in ['superblue1','superblue3','superblue4','superblue5','superblue7','superblue10','superblue16','superblue18']:
            benchmark_path = f'benchmarks/iccad2015/'+benchmark
            self.n_grid_x=224   
            self.n_grid_y=224
            benchmark_info = read_def(design_name=benchmark, benchmark_path=benchmark_path, n_macro=512)
        else:
            raise Exception("错误芯片名称")

    
        # Read node file
        self.node_info = benchmark_info["node_info"]
        self.node_info_raw_id_name = benchmark_info["node_info_raw_id_name"]
        self.node_cnt = benchmark_info["node_cnt"]
        self.port_info = benchmark_info["port_info"]
        # Read net file
        self.net_info = benchmark_info["net_info"]
        self.net_cnt = benchmark_info["net_cnt"]
        # Read pl file
        self.canvas_width = benchmark_info["canvas_width"]
        self.canvas_height = benchmark_info["canvas_height"]
        self.canvas_lx = benchmark_info['canvas_lx']
        self.canvas_ly = benchmark_info['canvas_ly']
        self.cell_name = benchmark_info["cell_name"]  # o1,02,03,04,...
        self.port_to_net_dict = benchmark_info["port_to_net_dict"]
        self.node_total_area = benchmark_info["node_total_area"]
        self.database = benchmark_info["database"] 
        self.node_to_net_dict = get_node_to_net_dict(node_info=self.node_info,net_info=self.net_info)
        
        self.grid_width=self.canvas_width/ self.n_grid_x     
        self.grid_height=self.canvas_height/ self.n_grid_y
        self.macro_lst = list(self.node_info.keys())
        self.scale_size()
        self.node_in_net_area()

        print(f"{benchmark} has {self.node_cnt} nodes and {self.net_cnt} nets.")
        print(f"canvas size: {round(self.canvas_width,2)} x {round(self.canvas_height,2)}\tgrid size: {round(self.grid_width,2)} x {round(self.grid_height,2)}\tgrid_num : {self.n_grid_x} x {self.n_grid_y}")

    def scale_size(self):
        node_id_ls = list(self.node_info.keys()).copy()
        for node_id in node_id_ls:
            self.node_info[node_id]["scaled_x"] = math.ceil(self.node_info[node_id]['size_x'] / self.grid_width)
            self.node_info[node_id]["scaled_y"] = math.ceil(self.node_info[node_id]['size_y'] / self.grid_height)
        print(f"macro尺寸网格化")
    
    def node_in_net_area(self):
        node_id_ls = list(self.node_info.keys()).copy()
        net_id_ls = list(self.net_info.keys()).copy()
        for net_id in net_id_ls:
            sum = 0
            for node_id in self.net_info[net_id]["nodes"].keys():
                sum += self.node_info[node_id]["area"]
            self.net_info[net_id]["area"] = sum
        for node_id in node_id_ls:
            self.node_info[node_id]["area_sum"] = 0
            for net_id in self.node_to_net_dict[node_id]:
                self.node_info[node_id]["area_sum"] += self.net_info[net_id]["area"]

    def topological_sort(self):
        adjacency = {}
        node_id_to_name=[]
        for net_name in self.net_info:
            if len(self.net_info[net_name]['nodes']) < 2:
                continue
            for node_name_1, node_name_2 in list(combinations(self.net_info[net_name]['nodes'], 2)):
                if node_name_1 not in adjacency:
                    adjacency[node_name_1] = set()
                if node_name_2 not in adjacency:
                    adjacency[node_name_2] = set()
                adjacency[node_name_1].add(node_name_2)
                adjacency[node_name_2].add(node_name_1)

        node_net_num = {n: len(self.node_to_net_dict[n]) for n in self.node_info}

        visited_node = set()
        add_node = max(node_net_num, key=lambda v: node_net_num[v]*1000+self.node_info[v]['area'])
        visited_node.add(add_node)
        node_id_to_name.append(add_node)
        node_net_num.pop(add_node)

        while len(node_id_to_name) < len(self.node_info):
            candidates = {}
            for node_name in visited_node:
                if node_name not in adjacency:
                    continue
                for node_name_2 in adjacency[node_name]:
                    if node_name_2 in visited_node:
                        continue
                    if node_name_2 not in candidates:
                        candidates[node_name_2] = 0
                    candidates[node_name_2] += 1
            for node_name in self.node_info:
                if node_name not in candidates and node_name not in visited_node:
                    candidates[node_name] = 0
            if len(candidates) > 0:
                candidates = {key: candidates[key] for key in sorted(candidates.keys())}
                if self.benchmark != 'ariane':
                    if self.benchmark == "bigblue3":
                        add_node = max(candidates, key=lambda v: candidates[v] * 1 + node_net_num[v] * 100000 + \
                                                                 self.node_info[v]['area'] * 1)
                    else:
                        add_node = max(candidates, key=lambda v: candidates[v] * 1 + node_net_num[v] * 1000 + \
                                                                 self.node_info[v]['area'] * 1)
                else:
                    add_node = max(candidates, key=lambda v: candidates[v] * 1 + node_net_num[v] * 1 + \
                                                             self.node_info[v]['area'] * 1)
            else:
                if self.benchmark != 'ariane':
                    if self.benchmark == "bigblue3":
                        add_node = max(node_net_num, key=lambda v: node_net_num[v] * 100000 + self.node_info[v]['area'] * 1)
                    else:
                        add_node = max(node_net_num, key=lambda v: node_net_num[v] * 1000 + self.node_info[v]['area'] * 1)
                else:
                    add_node = max(node_net_num, key=lambda v: node_net_num[v] * 1 + self.node_info[v]['area'] * 1)

            visited_node.add(add_node)
            node_id_to_name.append(add_node)
            node_net_num.pop(add_node)
        return node_id_to_name,len(node_id_to_name)

    def find_min_area_node(self):
        areas = [self.node_info[node]['area'] for node in self.macro_lst]
        min_area = min(areas)
        min_count = areas.count(min_area)
        min_nodes = [node for node in self.macro_lst if self.node_info[node]['area'] == min_area]
        min_nodes_w_h={(self.node_info[min_node]['size_x'],self.node_info[min_node]['size_y']) for min_node in min_nodes}
        return [min_nodes_w_h, min_count]

    def to_pl(self, macro_pos=None, fix_macro=True, batch_size=1000) -> str:
        if macro_pos is None:
            macro_pos = {
                macro: (
                    self.node_info[macro]["raw_x"],
                    self.node_info[macro]["raw_y"],
                )
                for macro in self.macro_lst
            }

        fixed = "/FIXED" if fix_macro else ""

        save_path =f"save_pl_or_def/{self.benchmark}/{self.benchmark}.pl"
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        with open(save_path, "w") as f:
            f.write("UCLA pl 1.0\n")
            f.write(f"# Created\t:\t{datetime.datetime.now().strftime('%b %d %Y')}\n\n")
            
            std_cell_count = 0
            batch = []
            for std_cell in self.cell_name:
                batch.append(f"{std_cell}\t0\t0\t:\tN\n")
                std_cell_count += 1
                
                if std_cell_count % batch_size == 0:
                    f.writelines(batch)
                    batch = []
            
            if batch:
                f.writelines(batch)
                batch = []
            
            macro_count = 0
            for macro, (x, y,_,_) in macro_pos.items():
                batch.append(f"{macro}\t{round(x + self.canvas_lx)}\t{round(y + self.canvas_ly)}\t:\tN {fixed}\n")
                macro_count += 1
                
                if macro_count % batch_size == 0:
                    f.writelines(batch)
                    batch = []
            
            if batch:
                f.writelines(batch)

        print(f".pl file saved to {save_path} (std_cells: {std_cell_count}, macros: {macro_count})")


    def to_def(self, macro_pos=None, fix_macro=True, batch_size=1000) -> str:
        if macro_pos is None:
            macro_pos = {}
        
        save_path = f"save_pl_or_def/{self.benchmark}/{self.benchmark}.def"
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        
        def_origin = list(reversed(self.database["def_origin"]))
        inv_ratio_x = self.database["scale_factor"]
        inv_ratio_y = inv_ratio_x

        with open(save_path, "w") as f:
            header = [
                "###############################################################\n",
                f"#  Generated on\t:\t{datetime.datetime.now().strftime('%b %d %Y')}\n",
                "###############################################################\n",
                def_origin.pop(),
                f"DIEAREA ( {self.database['diearea_rect'][0]} {self.database['diearea_rect'][1]} ) ( {self.database['diearea_rect'][2]} {self.database['diearea_rect'][3]} ) ;\n",
                def_origin.pop(),
                f"COMPONENTS {self.database['num_comps']} ;\n"
            ]
            f.writelines(header)

            node_list = list(self.database["nodes"].keys())
            batch = []
            nodes_processed = 0
            
            for node_name in node_list:
                node_info = self.database["nodes"][node_name]
                
                if node_name in macro_pos:
                    x, y,_,_ = macro_pos[node_name]
                    x = round(x * inv_ratio_x + self.canvas_lx)
                    y = round(y * inv_ratio_y + self.canvas_ly)
                    status = "FIXED" if fix_macro else "PLACED"
                    
                    component_entry = f"- {node_name} {node_info['node_type']}\n" + \
                                    f"\t+ {status} ( {x} {y} ) {node_info['dir']} ;\n"
                else:
                    component_entry = f"- {node_name} {node_info['node_type']}\n" + \
                                    f"\t+ PLACED ( {node_info['x']} {node_info['y']} ) {node_info['dir']} ;\n"
                
                batch.append(component_entry)
                nodes_processed += 1
                
                if nodes_processed % batch_size == 0:
                    f.writelines(batch)
                    batch = []
            if batch:
                f.writelines(batch)
            f.write("END COMPONENTS\n")

            while def_origin:
                f.write(def_origin.pop())

        print(f".def file saved to {save_path} (components: {nodes_processed})")


    def save_pl_or_def(self, macro_pos=None, fix_macro=True, batch_size=1000) -> str:
        if 'superblue' in self.benchmark:
            return self.to_def(macro_pos, fix_macro, batch_size)
        if 'adaptec' in self.benchmark or 'bigblue' in self.benchmark:
            return self.to_pl(macro_pos, fix_macro, batch_size)
    