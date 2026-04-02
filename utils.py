import csv
import numpy as np
import random
import os
import math
import copy


INF = 1e16
EPS = 1e-8

def get_n_power(hpwl):
    n_power = 0
    while hpwl > 1:
        hpwl /= 10
        n_power += 1
    hpwl *= 10
    n_power -= 1
    return hpwl, n_power

def save_record(filepath,filename,line):
    os.makedirs(filepath, exist_ok=True)
    filepath = filepath+'/'+filename
    with open(filepath, 'a+', newline='') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(line)

def read_record(path,read_line_idx):
    with open(path, 'r') as csvfile:
        reader = csv.reader(csvfile)
        for index, row in enumerate(reader):
            if index == read_line_idx:
                hpwl = eval(row[0])
                macro_pos = eval(row[1])
                return hpwl, macro_pos

def set_seed(seed):
    random.seed(seed)
    np.random.seed(seed)
    os.environ['PYTHONHASHSEED'] = str(seed)


def get_correct_offset(placedb,net_id,node_id):
    if ('adaptec' in placedb.benchmark) or ('bigblue' in placedb.benchmark):
        offset_x = 0.5 * placedb.node_info[node_id]["size_x"] + placedb.net_info[net_id]["nodes"][node_id]["x_offset"]
        offset_y = 0.5 * placedb.node_info[node_id]["size_y"] + placedb.net_info[net_id]["nodes"][node_id]["y_offset"]
    if 'superblue' in placedb.benchmark:
        offset_x = placedb.net_info[net_id]["nodes"][node_id]["x_offset"]
        offset_y = placedb.net_info[net_id]["nodes"][node_id]["y_offset"]
    return offset_x,offset_y

def plot_canvas_origin_size(placedb, macro_pos=None, scale_factor=1.0,plot_pins=True,label='0'):
    """绘制按比例缩放的画布布局图"""
    import matplotlib.pyplot as plt
    import matplotlib.patches as patches
    canvas_width = placedb.canvas_width * scale_factor
    canvas_height = placedb.canvas_height * scale_factor

    fig, ax = plt.subplots(figsize=(12, 12), dpi=1000)
    
    ax.set_xlim(0, canvas_width)
    ax.set_ylim(0, canvas_height)
    
    canvas_rect = patches.Rectangle((0, 0), canvas_width, canvas_height, fill=False,
                                  edgecolor='black',linewidth=2)
    ax.add_patch(canvas_rect)
    
    if macro_pos is None:
        for macro in placedb.macro_lst:
                x = placedb.node_info[macro]["raw_x"] * scale_factor
                y = placedb.node_info[macro]["raw_y"] * scale_factor
                w = placedb.node_info[macro]['size_x'] * scale_factor
                h = placedb.node_info[macro]['size_y'] * scale_factor
                rect = plt.Rectangle((x, y), w, h,fill=True, alpha=0.3, edgecolor='black', linewidth=0.5)
                plt.gca().add_patch(rect)
    else:
        for macro, (bl_x,bl_y,w,h) in macro_pos.items():
            x=bl_x*placedb.grid_width* scale_factor
            y=bl_y*placedb.grid_height* scale_factor
            w=w*placedb.grid_width* scale_factor
            h=h*placedb.grid_height* scale_factor
            rect = plt.Rectangle((x, y), w, h,fill=True, alpha=0.3, edgecolor='black', linewidth=0.5)
            plt.gca().add_patch(rect)

        if plot_pins:
            for net_id,network in placedb.net_info.items():
                for node_id, offsets in network['nodes'].items():
                    x_offset,y_offset=get_correct_offset(placedb,net_id,node_id)
                    pin_x=(macro_pos[node_id][0]*placedb.grid_width+x_offset)* scale_factor
                    pin_y=(macro_pos[node_id][1]*placedb.grid_height+y_offset)* scale_factor
                    plt.scatter(pin_x, pin_y, color='r', s=0.5, marker='.',facecolors='r')
    
    ax.set_aspect('equal')
    ax.axis('off')
    
    plt.tight_layout()
    filepath = 'IMG'
    os.makedirs(filepath, exist_ok=True)
    save_path = f'{filepath}/{placedb.benchmark}_'+label
    #plt.savefig(f'{save_path}.pdf', bbox_inches='tight')
    plt.savefig(f'{save_path}.pdf', bbox_inches='tight', pad_inches=0.1, dpi=1000)
    print(f"Saved in: {save_path}")


#----------------------------------------------------------
def _comp_net_hpwl(macro_pos, placedb):
    #assert len(macro_pos) = placedb.node_cnt
    net_hwpl = {}
    for net_name in placedb.net_info:
        max_x = 0.0
        min_x = placedb.canvas_width * 1.1
        max_y = 0.0
        min_y = placedb.canvas_height * 1.1
        for macro in placedb.net_info[net_name]["nodes"]:
            x_offset,y_offset=get_correct_offset(placedb,net_name,macro)
            pin_x = macro_pos[macro][0]*placedb.grid_width + x_offset
            pin_y = macro_pos[macro][1]*placedb.grid_height + y_offset
            max_x = max(pin_x, max_x)
            min_x = min(pin_x, min_x)
            max_y = max(pin_y, max_y)
            min_y = min(pin_y, min_y)
            
        net_hwpl[net_name] = (min_x, min_y, max_x, max_y)
    
    return net_hwpl

def _comp_res_hpwl(net_hpwl, placedb):
    hpwl = 0.0
    for net_name, bounding_box in net_hpwl.items():
        min_x, min_y, max_x, max_y = bounding_box 
        hpwl_temp = (max_x - min_x) + (max_y - min_y)
        
        if "weight" in placedb.net_info[net_name]:
            hpwl_temp *= placedb.net_info[net_name]["weight"]
        hpwl += hpwl_temp
    return hpwl

def _comp_res_congestion(net_hpwl, placedb):
    congestion = np.zeros((math.ceil(placedb.canvas_width), math.ceil(placedb.canvas_height)), dtype=np.float32)
    
    coords = np.array(list(net_hpwl.values()))
        
    coords[:, 0] = np.maximum(0, np.ceil(coords[:, 0]))  # min_x
    coords[:, 1] = np.maximum(0, np.ceil(coords[:, 1]))  # min_y
    coords[:, 2] = np.minimum(placedb.canvas_width, np.ceil(coords[:, 2]))   # max_x
    coords[:, 3] = np.minimum(placedb.canvas_height, np.ceil(coords[:, 3]))  # max_y
    
    delta_x = coords[:, 2] - coords[:, 0]
    delta_y = coords[:, 3] - coords[:, 1]
    
    valid_nets = (delta_x > 0) & (delta_y > 0)
    coords = coords[valid_nets]
    delta_x = delta_x[valid_nets]
    delta_y = delta_y[valid_nets]
    
    for i in range(len(coords)):
        min_x, min_y, max_x, max_y = coords[i].astype(int)
        congestion[min_x:max_x, min_y:max_y] += 1/delta_x[i] + 1/delta_y[i]
    
    k = max(1, int(congestion.size * 0.1))
    return np.partition(congestion.ravel(), -k)[-k:].mean()

def _comp_res_regularity(macro_pos, placedb):
    # since macro will exceed the chip canvas 
    x_dis_from_edge = 0
    y_dis_from_edge = 0
    total_area = 0
     
    for macro_name, (macro_scale_lx,macro_scale_ly,w,h) in macro_pos.items():
        macro_lx = macro_scale_lx * placedb.grid_width
        macro_ly = macro_scale_ly * placedb.grid_height
        macro_ux = macro_lx + placedb.node_info[macro_name]["size_x"]
        macro_uy = macro_ly + placedb.node_info[macro_name]["size_y"]
        area = placedb.node_info[macro_name]["area"]
        total_area += area
    
        x_dis_from_edge += min(macro_lx, max(placedb.canvas_width  - macro_ux, 0)) * area
        y_dis_from_edge += min(macro_ly, max(placedb.canvas_height - macro_uy, 0)) * area
    
    return (x_dis_from_edge + y_dis_from_edge) / total_area

def comp_res(macro_pos, placedb):         
    if len(macro_pos) == 0:
        return INF, INF, INF
    
    net_hpwl = _comp_net_hpwl(macro_pos=macro_pos, placedb=placedb)

    hpwl       = _comp_res_hpwl(net_hpwl, placedb)
    congestion = _comp_res_congestion(net_hpwl, placedb)
    regularity = _comp_res_regularity(macro_pos, placedb)
    print(f'HPWL: {hpwl} \tCongestion: {congestion} \tRegularity: {regularity}')
    return hpwl, congestion, regularity



def save_placement(self, macro_pos, n_eval):

    delete_file_name = None
    if len(self.placement_saving_lst) == self.n_max_saving_placement:
        delete_file_name = self.placement_saving_lst.pop(0)
    

    file_name = os.path.join(self.placement_save_path, 
                            f'{n_eval}_{self.args.design_name}.{self.args.file_format}')
    type_map = {
        "pl" : self.placedb.to_pl,
        "def" : self.placedb.to_def
    }
    content = type_map[self.args.file_format](macro_pos)
    with open(file_name, 'w') as f:
        f.write(content)
    
    if delete_file_name is not None:
        os.remove(delete_file_name)
    self.placement_saving_lst.append(file_name)
    assert len(self.placement_saving_lst) <= self.n_max_saving_placement
    

def get_wiremask(placedb,node_id, hpwl_info_for_each_net):
    wire_mask = np.zeros(shape=(placedb.n_grid_x, placedb.n_grid_y))
    for net_name in placedb.node_to_net_dict[node_id]:
        if net_name in hpwl_info_for_each_net:
            net_info = hpwl_info_for_each_net[net_name]            
            x_offset,y_offset=get_correct_offset(placedb,net_name,node_id)

            # Precompute conditions and values outside the loop
            x_grid = np.arange(placedb.n_grid_x) * placedb.grid_width + x_offset
            y_grid = np.arange(placedb.n_grid_y) * placedb.grid_height + y_offset

            x_min_diff = np.clip(net_info["x_min"] - x_grid, 0, None)
            x_max_diff = np.clip(x_grid - net_info["x_max"], 0, None)
            y_min_diff = np.clip(net_info["y_min"] - y_grid, 0, None)
            y_max_diff = np.clip(y_grid - net_info["y_max"], 0, None)

            # Update wire_mask using broadcasting
            wire_mask += np.add.outer(x_min_diff + x_max_diff, np.zeros(placedb.n_grid_y))
            wire_mask += np.add.outer(np.zeros(placedb.n_grid_x), y_min_diff + y_max_diff)
    return wire_mask

def get_positionmask(placedb, placed_macros,scaled_x,scaled_y):
    position_mask = np.ones(shape=(placedb.n_grid_x, placedb.n_grid_y)) * INF
    position_mask[:placedb.n_grid_x - scaled_x + 1, :placedb.n_grid_y - scaled_y + 1] = 1  #
    
    for node in placed_macros.keys():
        bottom_left_x = max(0, placed_macros[node][0] - scaled_x + 1)
        bottom_left_y = max(0, placed_macros[node][1] - scaled_y + 1)
        top_right_x = min(placedb.n_grid_x, placed_macros[node][0] + placedb.node_info[node]["scaled_x"])
        top_right_y = min(placedb.n_grid_y, placed_macros[node][1] + placedb.node_info[node]["scaled_y"])
        position_mask[bottom_left_x:top_right_x, bottom_left_y:top_right_y] = INF
    return position_mask

def cal_hpwl(placed_macros, placedb):
    hpwl = 0
    net_hpwl = {}
    for net_id in placedb.net_info.keys():
        for node_id in placedb.net_info[net_id]["nodes"]:
            if node_id not in placed_macros.keys():
                continue
            anchor_x=placedb.grid_width * placed_macros[node_id][0]
            anchor_y=placedb.grid_height * placed_macros[node_id][1]
            x_offset,y_offset=get_correct_offset(placedb,net_id,node_id)
            pin_x = anchor_x+x_offset
            pin_y = anchor_y+y_offset
            if net_id not in net_hpwl.keys():
                net_hpwl[net_id] = {}
                net_hpwl[net_id] = {"x_max": pin_x, "x_min": pin_x, "y_max": pin_y, "y_min": pin_y}
            else:
                if net_hpwl[net_id]["x_max"] < pin_x:
                    net_hpwl[net_id]["x_max"] = pin_x
                elif net_hpwl[net_id]["x_min"] > pin_x:
                    net_hpwl[net_id]["x_min"] = pin_x
                if net_hpwl[net_id]["y_max"] < pin_y:
                    net_hpwl[net_id]["y_max"] = pin_y
                elif net_hpwl[net_id]["y_min"] > pin_y:
                    net_hpwl[net_id]["y_min"] = pin_y
    for net_id in net_hpwl.keys():
        hpwl += net_hpwl[net_id]["x_max"] - net_hpwl[net_id]["x_min"] + net_hpwl[net_id]["y_max"] - net_hpwl[net_id]["y_min"]
    return hpwl,net_hpwl

def greedy_placer_es(placedb,placed_macros,repos_nodes_id,threshold_curve,guide_pos={}):
    posed_num=len(placed_macros)
    if posed_num>0:
        hpwl,hpwl_info_for_each_net = cal_hpwl(placed_macros, placedb)
        num_fix=len(placed_macros)
    else:
        hpwl=0
        hpwl_info_for_each_net={}
        num_fix=0
    minacc_ls = []

    for idx,node_id in enumerate(repos_nodes_id):
        x = placedb.node_info[node_id]["size_x"]
        y = placedb.node_info[node_id]["size_y"]
        scaled_x = placedb.node_info[node_id]["scaled_x"]
        scaled_y = placedb.node_info[node_id]["scaled_y"]

        position_mask=get_positionmask(placedb, placed_macros,scaled_x,scaled_y)
        loc_x_ls = np.where(position_mask == 1)[0]
        if len(loc_x_ls) == 0:
            print(f"Fix {num_fix} macros, no_legal_place at {node_id}({num_fix+idx+1}/{placedb.node_cnt})")
            hpwl = INF
            break

        wire_mask = get_wiremask(placedb,node_id, hpwl_info_for_each_net)
        wire_mask[position_mask == INF] = np.inf
        min_ele = np.min(wire_mask)
        hpwl += min_ele
        minacc_ls.append(hpwl)

        if hpwl > threshold_curve[num_fix+idx]:
            print(f"Fix {num_fix} macros, Early Stop at {node_id}({num_fix+idx+1}/{placedb.node_cnt})")
            hpwl = INF
            break

        # -------------------------------------------------------
        available_scale_x = list(np.where(wire_mask == min_ele)[0])
        available_scale_y = list(np.where(wire_mask == min_ele)[1])
        available_scale_coor = list(zip(available_scale_x, available_scale_y))
        available_scale_coor_array = np.array(available_scale_coor)

        if node_id in guide_pos:    
            grid_size_array = np.array([placedb.grid_width, placedb.grid_height])
            grid_pos = np.array(guide_pos[node_id][:2])
            dis_array = np.linalg.norm(np.multiply(available_scale_coor_array - grid_pos, grid_size_array), axis=1,ord=1)
            chosen_idx = np.argmin(dis_array)
        else:
            chosen_idx = random.choice(range(len(available_scale_x)))

        chosen_scale_x = available_scale_x[chosen_idx]
        chosen_scale_y = available_scale_y[chosen_idx]
        placed_macros[node_id] = (chosen_scale_x, chosen_scale_y,scaled_x,scaled_y)

        anchor_x=chosen_scale_x*placedb.grid_width
        anchor_y=chosen_scale_y*placedb.grid_height
        for net_name in placedb.node_to_net_dict[node_id]:
            x_offset,y_offset=get_correct_offset(placedb,net_name,node_id)
            pin_x=x_offset+anchor_x
            pin_y=y_offset+anchor_y
            if net_name not in hpwl_info_for_each_net.keys():
                hpwl_info_for_each_net[net_name] = {
                    "x_max": pin_x, "x_min": pin_x,
                    "y_max": pin_y, "y_min": pin_y,
                }
            else:
                if hpwl_info_for_each_net[net_name]["x_max"] < pin_x:
                    hpwl_info_for_each_net[net_name]["x_max"] = pin_x
                elif hpwl_info_for_each_net[net_name]["x_min"] > pin_x:
                    hpwl_info_for_each_net[net_name]["x_min"] = pin_x
                if hpwl_info_for_each_net[net_name]["y_max"] < pin_y:
                    hpwl_info_for_each_net[net_name]["y_max"] = pin_y
                elif hpwl_info_for_each_net[net_name]["y_min"] > pin_y:
                    hpwl_info_for_each_net[net_name]["y_min"] = pin_y
    return placed_macros, hpwl,minacc_ls

def select_macros(node_id_ls,macro_pos,ratio=0.4):
    indices = np.random.choice(len(node_id_ls), size=int(len(node_id_ls)*ratio), replace=False)
    indices.sort()
    repos_nodes_id = []
    for idx in indices:
        repos_nodes_id.append(node_id_ls[idx])
    fixed_macros=copy.deepcopy(macro_pos)
    for node in repos_nodes_id:
        del fixed_macros[node]
    return fixed_macros, repos_nodes_id