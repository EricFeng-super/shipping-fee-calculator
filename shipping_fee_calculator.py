import math


def get_valid_float_input(prompt):
    """获取有效的浮点型输入，处理用户输入非数字的情况"""
    while True:
        try:
            value = float(input(prompt))
            return value
        except ValueError:
            print("输入错误！请输入有效的数字（如 12.5、7 等）")


def get_valid_address_code():
    """获取有效的收货地址代号（1=美国，2=非美国）"""
    while True:
        try:
            code = int(input("请输入收货地址代号（1=美国，2=非美国）："))
            if code in [1, 2]:
                return code
            else:
                print("输入错误！仅支持输入 1 或 2（1=美国，2=非美国）")
        except ValueError:
            print("输入错误！请输入数字 1 或 2")


def calculate_freight():
    """核心运费计算逻辑"""
    # 新增：第一步输入收货地址代号
    address_code = get_valid_address_code()
    is_usa = address_code == 1
    print(f"\n===== 地址判定结果 =====")
    if is_usa:
        print("✅ 收货地址为美国，执行全物流方案运费计算逻辑")
    else:
        print("✅ 收货地址为非美国，仅执行1861物流方案（非折扣公式）计算逻辑")

    # 1. 输入并验证重量
    h = get_valid_float_input("请输入订单商品的总重量（KG）：")
    print(f"\n===== 重量验证结果 =====")

    # 定义各物流方案的重量区间
    logistics_rules = {
        "1861-HY全球特惠（普货）": {"min": 0, "max": 30, "code": "1861"},
        "3421-美国专线-UPS特快小货": {"min": 0, "max": 20, "code": "3421"},
        "4181-美国空派大陆直发特快": {"min": 12, "max": float('inf'), "code": "4181"},
        "7481-大陆UPS特快小货包税6000": {"min": 0, "max": 20, "code": "7481"}
    }

    # 2. 判定匹配的物流方案（非美国地址仅保留1861）
    matched_logistics = {}
    if is_usa:
        # 美国地址：正常判定所有方案
        for name, rule in logistics_rules.items():
            if rule["min"] <= h <= rule["max"]:
                matched_logistics[name] = rule
                print(
                    f"✅ {name}：重量 {h}KG 符合区间 [{rule['min']}, {rule['max'] if rule['max'] != float('inf') else '∞'}]KG")
            else:
                print(
                    f"❌ {name}：重量 {h}KG 不符合区间 [{rule['min']}, {rule['max'] if rule['max'] != float('inf') else '∞'}]KG")
    else:
        # 非美国地址：仅判定1861
        name = "1861-HY全球特惠（普货）"
        rule = logistics_rules[name]
        if rule["min"] <= h <= rule["max"]:
            matched_logistics[name] = rule
            print(f"✅ {name}：重量 {h}KG 符合区间 [{rule['min']}, {rule['max'] if rule['max'] != float('inf') else '∞'}]KG")
        else:
            print(f"❌ {name}：重量 {h}KG 不符合区间 [{rule['min']}, {rule['max'] if rule['max'] != float('inf') else '∞'}]KG")

    if not matched_logistics:
        print("\n⚠️  没有匹配的物流方案！程序结束")
        return

    # 3. 判断是否走运费打折逻辑（仅美国地址生效，非美国强制非折扣）
    is_discount = False
    if is_usa:
        is_discount = 1.5 <= h <= 7
        print(f"\n===== 折扣判定结果 =====")
        if is_discount:
            print(f"重量 {h}KG 处于 1.5-7KG 折扣区间，将按折扣公式计算运费")
        else:
            print(f"重量 {h}KG 不处于折扣区间，将按原价公式计算运费")
    else:
        print(f"\n===== 折扣判定结果 =====")
        print(f"非美国地址，强制使用1861非折扣公式计算运费")

    # 4. 收集通用参数和各方案专属参数
    params = {"h": h}
    # 通用参数x（所有方案都需要）
    params["x"] = get_valid_float_input("\n请输入购买商品折扣前的总价（需含定制费，人民币元）：")
    # 通用参数z（汇率）
    params["z"] = get_valid_float_input("请输入当前人民币兑换美元的汇率：")

    # 按地址/折扣逻辑收集参数
    if is_usa:
        # 美国地址：按原逻辑收集参数
        if is_discount:
            # 折扣区间需要的参数
            params["y1"] = get_valid_float_input("请输入4241专属匹配的一口价（人民币元）：")
            params["y2"] = get_valid_float_input("请输入3421专属匹配的一口价（人民币元）：")
            params["u"] = get_valid_float_input("请输入1861专属匹配的单价（人民币元）：")
            params["f"] = get_valid_float_input("请输入1861专属匹配的挂号费（人民币元）：")
        else:
            # 非折扣区间：按需收集参数
            if "4181-美国空派大陆直发特快" in matched_logistics:
                params["k"] = get_valid_float_input("请输入4181专属的单价（人民币元）：")
            if "3421-美国专线-UPS特快小货" in matched_logistics:
                params["y2"] = get_valid_float_input("请输入3421专属匹配的一口价（人民币元）：")
            if "7481-大陆UPS特快小货包税6000" in matched_logistics:
                params["y1"] = get_valid_float_input("请输入7481专属匹配的一口价（人民币元）：")
            if "1861-HY全球特惠（普货）" in matched_logistics:
                params["u"] = get_valid_float_input("请输入1861专属匹配的单价（人民币元）：")
                params["f"] = get_valid_float_input("请输入1861专属匹配的挂号费（人民币元）：")
    else:
        # 非美国地址：仅收集1861需要的参数
        params["u"] = get_valid_float_input("请输入1861专属匹配的单价（人民币元）：")
        params["f"] = get_valid_float_input("请输入1861专属匹配的挂号费（人民币元）：")

    # 5. 定义运费计算公式
    def calc_1861(params):
        """计算1861运费"""
        h, u, f, z, x = params["h"], params["u"], params["f"], params["z"], params["x"]
        if is_usa and is_discount:
            # 美国地址+折扣区间：折扣公式
            part = 1.25 * math.pow((h * u + f) / z, 0.81)
            freight = (x + part + 0.3) / (1 - 0.029) - x
        else:
            # 非美国地址 或 美国地址非折扣区间：非折扣公式
            part = (h * u + f) / z
            freight = (x + part + 0.3) / (1 - 0.029) - x
        return round(freight, 2)  # 保留2位小数

    def calc_3421(params):
        """计算3421运费（仅美国地址生效）"""
        h, u, f, z, x, y2 = params["h"], params["u"], params["f"], params["z"], params["x"], params["y2"]
        if is_discount:
            # 折扣公式
            part1 = y2 / z
            part2 = (h * u + f) / z - 1.25 * math.pow((h * u + f) / z, 0.81)
            freight = (x + (part1 - part2) + 0.3) / (1 - 0.029) - x
        else:
            # 非折扣公式
            part = y2 / z
            freight = (x + part + 0.3) / (1 - 0.029) - x
        return round(freight, 2)

    def calc_4181(params):
        """计算4181运费（仅美国地址+非折扣区间生效）"""
        h, k, z, x = params["h"], params["k"], params["z"], params["x"]
        # 4181只有非折扣公式
        part = (h * 1.15 * k) / z
        freight = (x + part + 0.3) / (1 - 0.029) - x
        return round(freight, 2)

    def calc_7481(params):
        """计算7481运费（仅美国地址生效）"""
        h, u, f, z, x, y1 = params["h"], params.get("u", 0), params.get("f", 0), params["z"], params["x"], params["y1"]
        if is_discount:
            # 折扣公式
            part1 = y1 / z
            part2 = (h * u + f) / z - 1.25 * math.pow((h * u + f) / z, 0.81)
            freight = (x + (part1 - part2) + 0.3) / (1 - 0.029) - x
        else:
            # 非折扣公式
            part = y1 / z
            freight = (x + part + 0.3) / (1 - 0.029) - x
        return round(freight, 2)

    # 6. 计算各匹配方案的运费
    freight_results = {}
    print(f"\n===== 运费计算结果（单位：美元） =====")

    if is_usa:
        # 美国地址：计算所有匹配方案
        # 计算前三个方案（1861/3421/4181）
        first_three = ["1861-HY全球特惠（普货）", "3421-美国专线-UPS特快小货", "4181-美国空派大陆直发特快"]
        first_three_results = {}

        for name in first_three:
            if name in matched_logistics:
                code = logistics_rules[name]["code"]
                if code == "1861":
                    freight = calc_1861(params)
                elif code == "3421":
                    freight = calc_3421(params)
                elif code == "4181":
                    freight = calc_4181(params)
                first_three_results[name] = freight
                freight_results[name] = freight
                print(f"{name}：{freight} 美元")

        # 计算7481
        if "7481-大陆UPS特快小货包税6000" in matched_logistics:
            freight_7481 = calc_7481(params)
            freight_results["7481-大陆UPS特快小货包税6000"] = freight_7481
            print(f"7481-大陆UPS特快小货包税6000：{freight_7481} 美元")

        # 7. 输出前三个方案的最低价
        if first_three_results:
            min_name = min(first_three_results, key=first_three_results.get)
            min_freight = first_three_results[min_name]
            print(f"\n===== 最终对比结果 =====")
            print(f"🔥 前三个物流方案中，最便宜的是：{min_name}，运费 {min_freight} 美元")
            if "7481-大陆UPS特快小货包税6000" in freight_results:
                print(f"🚀 7481-大陆UPS特快小货包税6000 运费：{freight_results['7481-大陆UPS特快小货包税6000']} 美元")
        else:
            print("\n⚠️  前三个物流方案无匹配项，仅输出7481运费（如有）")
    else:
        # 非美国地址：仅计算1861
        name = "1861-HY全球特惠（普货）"
        freight = calc_1861(params)
        freight_results[name] = freight
        print(f"{name}：{freight} 美元")
        print(f"\n===== 最终对比结果 =====")
        print(f"📌 非美国地址仅支持1861物流方案，运费：{freight} 美元")


if __name__ == "__main__":
    print("===== 物流运费计算器 =====")
    print("使用说明：请按提示输入信息，程序会自动计算各物流方案运费\n")
    calculate_freight()
    print("\n程序执行完成！")
    # 多币种 比如加拿大运费=美国运费*币种汇率*1.02
