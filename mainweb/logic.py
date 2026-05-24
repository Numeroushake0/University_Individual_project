from models import Hardware

def calculate_best_build(prefs):
    budget = prefs.get('budget', 0)
    req_socket = prefs.get('socket', 'any')
    req_power = prefs.get('power', 'auto')
    req_color = prefs.get('color', 'any')

    all_items = Hardware.query.filter(Hardware.price > 0).all()
    parts = {}
    for item in all_items:
        if item.category not in parts:
            parts[item.category] = []
        parts[item.category].append(item)

    req_cats = ['CPU', 'GPU', 'Motherboard', 'RAM', 'SSD', 'PSU', 'Case', 'Cooling']
    for cat in req_cats:
        if cat not in parts or not parts[cat]:
            print(f"DEBUG: Немає деталей в категорії {cat}")
            return None

    best_build = None
    max_price = 0

    cpus = sorted(parts['CPU'], key=lambda x: x.price, reverse=True)
    gpus = sorted(parts['GPU'], key=lambda x: x.price, reverse=True)

    for cpu in cpus:
        if req_socket != 'any' and cpu.socket != req_socket:
            continue

        for gpu in gpus:
            current_build = {'CPU': cpu, 'GPU': gpu}
            current_price = cpu.price + gpu.price
            
            if current_price >= budget:
                continue 

            mobs = [m for m in parts['Motherboard'] if m.socket == cpu.socket]
            if req_color != 'any': 
                mobs = [m for m in mobs if m.color == req_color or not m.color]
            
            if not mobs: continue
            mobo = min(mobs, key=lambda x: x.price)
            current_build['Motherboard'] = mobo
            current_price += mobo.price

            coolers = [c for c in parts['Cooling'] if c.socket == cpu.socket or c.socket == 'Universal' or not c.socket]
            if not coolers: continue
            cooler = min(coolers, key=lambda x: x.price)
            current_build['Cooling'] = cooler
            current_price += cooler.price

            cpu_w = cpu.power_w or 65
            gpu_w = gpu.power_w or 200
            required_w = cpu_w + gpu_w + 150 
            
            target_psu_w = int(req_power) if req_power != 'auto' else required_w
            
            psus = [p for p in parts['PSU'] if (p.power_w or 0) >= target_psu_w]
            if not psus: continue
            psu = min(psus, key=lambda x: x.price)
            current_build['PSU'] = psu
            current_price += psu.price

            failed = False
            for cat in ['RAM', 'SSD', 'Case']:
                items = parts[cat]
                if req_color != 'any':
                    items = [i for i in items if i.color == req_color or not i.color]
                
                if not items:
                    failed = True
                    break
                    
                best_item = min(items, key=lambda x: x.price)
                current_build[cat] = best_item
                current_price += best_item.price

            if failed:
                continue

            if current_price <= budget:
                if current_price > max_price:
                    max_price = current_price
                    best_build = {
                        'parts': current_build,
                        'total_price': round(current_price, 2)
                    }

    return best_build