from flask import Flask, render_template, request, jsonify
import math

app = Flask(__name__)

LOGISTICS_RULES = {
    "1861-HY全球特惠（普货）": {"min": 0, "max": 30, "code": "1861"},
    "3421-美国专线-UPS特快小货": {"min": 0, "max": 20, "code": "3421"},
    "4181-美国空派大陆直发特快": {"min": 12, "max": float('inf'), "code": "4181"},
    "7481-大陆UPS特快小货包税6000": {"min": 0, "max": 20, "code": "7481"}
}


def validate_params(address_code, h, x, z, y1, y2, u, f, k):
    errors = []

    if address_code not in [1, 2]:
        errors.append({"field": "address_code", "message": "收货地址只能是1（美国）或2（非美国）"})
    
    if h <= 0:
        errors.append({"field": "h", "message": "订单商品总重量为必填字段，且必须大于0"})
    
    if x <= 0:
        errors.append({"field": "x", "message": "商品折扣前总价为必填字段，且必须大于0"})
    
    if z <= 0:
        errors.append({"field": "z", "message": "人民币兑换美元汇率为必填字段，且必须大于0"})

    is_usa = address_code == 1
    is_discount = is_usa and (1.5 <= h <= 7)

    if is_usa:
        matched_logistics = {}
        for name, rule in LOGISTICS_RULES.items():
            if rule["min"] <= h <= rule["max"]:
                matched_logistics[name] = rule

        if is_discount:
            if y1 is None:
                errors.append({"field": "y1", "message": "7481专属匹配的一口价为必填字段"})
            if y2 is None:
                errors.append({"field": "y2", "message": "3421专属匹配的一口价为必填字段"})
            if u is None:
                errors.append({"field": "u", "message": "1861专属匹配的单价为必填字段"})
            if f is None:
                errors.append({"field": "f", "message": "1861专属匹配的挂号费为必填字段"})
        else:
            if "4181-美国空派大陆直发特快" in matched_logistics and k is None:
                errors.append({"field": "k", "message": "4181专属的单价为必填字段"})
            if "3421-美国专线-UPS特快小货" in matched_logistics and y2 is None:
                errors.append({"field": "y2", "message": "3421专属匹配的一口价为必填字段"})
            if "7481-大陆UPS特快小货包税6000" in matched_logistics and y1 is None:
                errors.append({"field": "y1", "message": "7481专属匹配的一口价为必填字段"})
            if "1861-HY全球特惠（普货）" in matched_logistics:
                if u is None:
                    errors.append({"field": "u", "message": "1861专属匹配的单价为必填字段"})
                if f is None:
                    errors.append({"field": "f", "message": "1861专属匹配的挂号费为必填字段"})
    else:
        if u is None:
            errors.append({"field": "u_non_usa", "message": "1861专属匹配的单价为必填字段"})
        if f is None:
            errors.append({"field": "f_non_usa", "message": "1861专属匹配的挂号费为必填字段"})

    return errors


def calculate_freight_api(address_code, h, x, z, y1=None, y2=None, u=None, f=None, k=None):
    is_usa = address_code == 1
    is_discount = False
    if is_usa:
        is_discount = 1.5 <= h <= 7

    matched_logistics = {}
    if is_usa:
        for name, rule in LOGISTICS_RULES.items():
            if rule["min"] <= h <= rule["max"]:
                matched_logistics[name] = rule
    else:
        name = "1861-HY全球特惠（普货）"
        rule = LOGISTICS_RULES[name]
        if rule["min"] <= h <= rule["max"]:
            matched_logistics[name] = rule

    if not matched_logistics:
        return {"error": "没有匹配的物流方案"}

    params = {
        "h": h,
        "x": x,
        "z": z,
        "y1": y1,
        "y2": y2,
        "u": u,
        "f": f,
        "k": k
    }

    def calc_1861(params):
        h, u, f, z, x = params["h"], params["u"], params["f"], params["z"], params["x"]
        if is_usa and is_discount:
            part = 1.25 * math.pow((h * u + f) / z, 0.81)
            freight = (x + part + 0.3) / (1 - 0.029) - x
        else:
            part = (h * u + f) / z
            freight = (x + part + 0.3) / (1 - 0.029) - x
        return round(freight, 2)

    def calc_3421(params):
        h, u, f, z, x, y2 = params["h"], params["u"], params["f"], params["z"], params["x"], params["y2"]
        if is_discount:
            part1 = y2 / z
            part2 = (h * u + f) / z - 1.25 * math.pow((h * u + f) / z, 0.81)
            freight = (x + (part1 - part2) + 0.3) / (1 - 0.029) - x
        else:
            part = y2 / z
            freight = (x + part + 0.3) / (1 - 0.029) - x
        return round(freight, 2)

    def calc_4181(params):
        h, k, z, x = params["h"], params["k"], params["z"], params["x"]
        part = (h * 1.15 * k) / z
        freight = (x + part + 0.3) / (1 - 0.029) - x
        return round(freight, 2)

    def calc_7481(params):
        h, u, f, z, x, y1 = params["h"], params["u"], params["f"], params["z"], params["x"], params["y1"]
        if is_discount:
            part1 = y1 / z
            part2 = (h * u + f) / z - 1.25 * math.pow((h * u + f) / z, 0.81)
            freight = (x + (part1 - part2) + 0.3) / (1 - 0.029) - x
        else:
            part = y1 / z
            freight = (x + part + 0.3) / (1 - 0.029) - x
        return round(freight, 2)

    freight_results = {}
    details = []

    if is_usa:
        first_three = ["1861-HY全球特惠（普货）", "3421-美国专线-UPS特快小货", "4181-美国空派大陆直发特快"]
        first_three_results = {}

        for name in first_three:
            if name in matched_logistics:
                code = LOGISTICS_RULES[name]["code"]
                if code == "1861":
                    freight = calc_1861(params)
                elif code == "3421":
                    freight = calc_3421(params)
                elif code == "4181":
                    freight = calc_4181(params)
                first_three_results[name] = freight
                freight_results[name] = freight
                details.append({
                    "name": name,
                    "code": code,
                    "freight": freight,
                    "matched": True
                })
            else:
                details.append({
                    "name": name,
                    "code": LOGISTICS_RULES[name]["code"],
                    "freight": None,
                    "matched": False,
                    "reason": f"重量 {h}KG 不符合区间 [{LOGISTICS_RULES[name]['min']}, {LOGISTICS_RULES[name]['max'] if LOGISTICS_RULES[name]['max'] != float('inf') else '∞'}]KG"
                })

        if "7481-大陆UPS特快小货包税6000" in matched_logistics:
            freight_7481 = calc_7481(params)
            freight_results["7481-大陆UPS特快小货包税6000"] = freight_7481
            details.append({
                "name": "7481-大陆UPS特快小货包税6000",
                "code": "7481",
                "freight": freight_7481,
                "matched": True
            })
        else:
            details.append({
                "name": "7481-大陆UPS特快小货包税6000",
                "code": "7481",
                "freight": None,
                "matched": False,
                "reason": f"重量 {h}KG 不符合区间 [{LOGISTICS_RULES['7481-大陆UPS特快小货包税6000']['min']}, {LOGISTICS_RULES['7481-大陆UPS特快小货包税6000']['max'] if LOGISTICS_RULES['7481-大陆UPS特快小货包税6000']['max'] != float('inf') else '∞'}]KG"
            })

        result = {
            "is_usa": is_usa,
            "is_discount": is_discount,
            "weight": h,
            "freight_results": freight_results,
            "details": details,
            "summary": {}
        }

        if first_three_results:
            min_name = min(first_three_results, key=first_three_results.get)
            min_freight = first_three_results[min_name]
            result["summary"]["min_first_three"] = {
                "name": min_name,
                "freight": min_freight
            }

        if "7481-大陆UPS特快小货包税6000" in freight_results:
            result["summary"]["7481"] = {
                "name": "7481-大陆UPS特快小货包税6000",
                "freight": freight_results["7481-大陆UPS特快小货包税6000"]
            }

    else:
        name = "1861-HY全球特惠（普货）"
        freight = calc_1861(params)
        freight_results[name] = freight
        details.append({
            "name": name,
            "code": "1861",
            "freight": freight,
            "matched": True
        })

        result = {
            "is_usa": is_usa,
            "is_discount": is_discount,
            "weight": h,
            "freight_results": freight_results,
            "details": details,
            "summary": {
                "only_option": {
                    "name": name,
                    "freight": freight
                }
            }
        }

    return result


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/calculate', methods=['POST'])
def calculate():
    try:
        address_code = int(request.form.get('address_code', 1))
        h = float(request.form.get('h', 0))
        x = float(request.form.get('x', 0))
        z = float(request.form.get('z', 0))

        y1_val = request.form.get('y1', '')
        y2_val = request.form.get('y2', '')
        u_val = request.form.get('u', '')
        f_val = request.form.get('f', '')
        k_val = request.form.get('k', '')
        u_non_usa_val = request.form.get('u_non_usa', '')
        f_non_usa_val = request.form.get('f_non_usa', '')

        y1 = float(y1_val) if y1_val else None
        y2 = float(y2_val) if y2_val else None
        u = float(u_val) if u_val else (float(u_non_usa_val) if u_non_usa_val else None)
        f = float(f_val) if f_val else (float(f_non_usa_val) if f_non_usa_val else None)
        k = float(k_val) if k_val else None

        errors = validate_params(address_code, h, x, z, y1, y2, u, f, k)
        if errors:
            return jsonify({"errors": errors}), 400

        result = calculate_freight_api(address_code, h, x, z, y1, y2, u, f, k)
        return jsonify(result)
    except ValueError as e:
        return jsonify({"error": f"参数格式错误：{str(e)}"}), 400
    except Exception as e:
        return jsonify({"error": f"计算错误：{str(e)}"}), 500


if __name__ == '__main__':
    app.run(host="0.0.0.0", port=5002, debug=True)