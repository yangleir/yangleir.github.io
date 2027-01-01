---
title: "GNSS浮标海面高度向中国85国家高程基准转换技术报告"
date: 2026-02-10 08:30:25
updated: 2026-02-10 08:30:25
slug: gnss-buoy-wgs84-china-1985
permalink: 2026/02/10/gnss-buoy-wgs84-china-1985/
mathjax: true
tags:
  - GNSS
  - GNSS浮标
  - 大地测量
---

## 摘要

GNSS浮标直接测得的海面高度以WGS-84椭球面为参考，属于纯几何量，无法直接用于中国工程高程体系。将其转换至1985国家高程基准需经历"椭球高→正常高"的关键跨越，核心公式为 **$H = h - \zeta$**，其中 $\zeta$ 为似大地水准面与椭球面之间的高程异常。中国采用基于Molodensky理论的正常高系统，参考面为似大地水准面而非大地水准面，这是区别于欧美正高系统的根本特征。本报告系统阐述从WGS-84椭球高到85高程的完整转换理论、流程、可用模型与开源工具，并给出误差预算与工程实践指南。在最优配置下（PPK短基线 + 省级精化似大地水准面模型），转换总精度可达 **$\pm 3\text{--}5\text{ cm}$**；采用EGM2008全球模型则约为 **$\pm 15\text{--}25\text{ cm}$**。

---

## 1 引言

### 1.1 问题背景

GNSS浮标技术在海洋测绘、验潮站校核、卫星高度计定标以及海上风电工程中应用日益广泛。浮标搭载测量型GNSS接收机，通过PPK、PPP或RTK解算后获得天线相位中心的三维坐标，其高程分量为相对于WGS-84参考椭球的**椭球高（ellipsoidal height）$h$**。然而，中国所有工程测量均使用**1985国家高程基准**下的正常高。如何将GNSS浮标实测的瞬时海面椭球高准确转换为85高程，是海洋测量工程中的关键环节。

### 1.2 报告目标与结构

本报告面向工程测量应用人员，兼顾理论基础与实际操作。全文分为七个部分：第2节阐述高程系统理论基础；第3节描述完整转换流程；第4节介绍可用的高程异常模型；第5节讲解开源工具应用；第6节进行误差分析与精度评估；第7节给出工程应用指南与结论。

---

## 2 高程系统理论基础

### 2.1 WGS-84椭球与椭球高

WGS-84（World Geodetic System 1984）是GPS系统采用的地心地固坐标系，由美国国家地理空间情报局（NGA）维护。其参考椭球由四个基本参数定义：

| 参数 | 符号 | 数值 |
|------|------|------|
| 长半轴 | $a$ | **$6\,378\,137.0\text{ m}$** |
| 扁率倒数 | $1/f$ | **$298.257\,223\,563$** |
| 地心引力常数 | $GM$ | $3.986\,004\,418 \times 10^{14} \text{ m}^3/\text{s}^2$ |
| 地球自转角速度 | $\omega$ | $7.292 115 \times 10^{-5} \text{ rad/s}$ |

**椭球高 $h$** 定义为地面点沿椭球法线方向到椭球面的距离。它是一个纯几何量，不包含重力场信息。GNSS接收机首先解算地心直角坐标 $(X, Y, Z)$，再转换为大地坐标 $(\phi, \lambda, h)$。椭球高无法反映水准面走向与水流方向，因此不能直接用于工程测量。

### 2.2 大地水准面与大地水准面差距

**大地水准面（geoid）** 是地球重力场中与静止平均海面最佳拟合的等位面。其物理特征是：重力方向处处与该面正交，水在该面上无流动趋势。大地水准面相对于参考椭球的距离称为**大地水准面差距（geoid undulation）$N$**，全球范围内 $N$ 的变化从约 **$+85\text{ m}$**（爱尔兰西部）到 **$-106\text{ m}$**（印度南部）。

大地水准面与平均海面并不完全重合。由于洋流、温盐差异和气压变化等因素产生的海面地形（Sea Surface Topography），二者偏差可达 $1\text{--}2\text{ m}$。

正高系统中的基本关系为：

> **$h = H_{\text{正高}} + N$**

其中 $H_{\text{正高}}$ 为沿铅垂线从大地水准面量到地面点的正高（orthometric height）。

### 2.3 似大地水准面与高程异常

苏联大地测量学家 **Molodensky（莫洛坚斯基）** 于1945年指出，正高的严格计算需要知道大地水准面到地面之间地壳的密度分布，而这在实际中无法精确获得。为避免这一根本困难，他提出了**正常高（normal height）** 和**似大地水准面（quasi-geoid）** 的概念。

正常高定义为：

> **$H^N = C / \bar{\gamma}$**

其中 $C$ 为位势差（即参考面与测点之间的重力位差），$\bar{\gamma}$ 为椭球面到正常高 $H^N$ 处的**平均正常重力**——这是可以从椭球参数严格计算的量，完全不依赖密度假设。

**似大地水准面**是正常高为零的几何面。它在数学上接近大地水准面，但**不是等位面**。椭球面到似大地水准面的距离称为**高程异常（height anomaly）$\zeta$**。正常高系统的基本关系为：

> **$h = H^N + \zeta$**

即：**$H^N = h - \zeta$**（正常高 = 椭球高 − 高程异常）

### 2.4 高程异常 ζ 与大地水准面差距 N 的区别

这是最容易混淆的概念。二者的关系为：

> **$N - \zeta \approx (\Delta g_B \cdot H) / \bar{\gamma}$**

其中 $\Delta g_B$ 为布格重力异常，$H$ 为高程，$\bar{\gamma}$ 为平均正常重力。

**关键结论**：
- **在海面上（$H \approx 0$）：$\zeta \approx N$**，大地水准面与似大地水准面重合，二者差异可忽略
- **在平原地区（$H < 200\text{ m}$）**：差值通常小于数厘米
- **在高山地区（如青藏高原）**：差值可达 **数米甚至 $6\text{ m}$ 以上**

对于GNSS浮标海面测量，由于测点位于海面（$H \approx 0$），使用大地水准面差距 $N$ 代替高程异常 $\zeta$ 引入的误差极小（$< 1\text{ cm}$）。但在理论上，中国85高程基准严格要求使用高程异常 $\zeta$。

### 2.5 中国1985国家高程基准

**1985国家高程基准**是中国现行法定高程基准，其定义要素如下：

| 要素 | 说明 |
|------|------|
| 验潮站 | 青岛大港验潮站（黄海沿岸） |
| 潮汐观测时段 | **$1952\text{--}1979$年（28年）** |
| 平均海面高度 | 验潮站标尺零点以上 $242.89\text{ cm}$ |
| 水准原点高程 | **$72.260\text{ m}$**（位于青岛观象山） |
| 高程系统 | **正常高系统**（基于Molodensky理论） |
| 参考面 | **似大地水准面**（非大地水准面） |
| 正式启用 | 1987年5月 |

该基准取代了1956年黄海高程系统。1956系统仅基于7年潮汐数据（1950–1956），且早期记录存在约 $20\text{ cm}$ 误差。两个基准之间的关系为：

> **$H_{1985} = H_{1956} - 0.029\text{ m}$**

即1985基准面较1956系统高 $0.029\text{ m}$（相当于重新计算的平均海面更高）。

值得注意的是，截至2019年，青岛验潮站平均海面已比1985基准值上升约 **$4.556\text{ cm}$**，上升速率约为 $1.62\text{ mm}$/年。

### 2.6 CGCS2000与WGS-84的关系

2000国家大地坐标系（CGCS2000，EPSG:4490）是中国现行法定地心坐标系。其椭球参数与WGS-84极为接近：

| 参数 | CGCS2000 | WGS-84 | 差异 |
|------|----------|--------|------|
| 长半轴 a | $6\,378\,137.0\text{ m}$ | $6\,378\,137.0\text{ m}$ | 0 |
| 1/f | $298.257\,222\,101$ | $298.257\,223\,563$ | $\sim 1.5 \times 10^{-6}$ |
| GM | $3.986\,004\,418 \times 10^{14}$ | $3.986\,004\,418 \times 10^{14}$ | 0 |

扁率的微小差异导致椭球高在极区最大偏差仅 **$0.1\text{ mm}$**，经纬度差异在亚毫米量级。**对于工程实践，CGCS2000与WGS-84可视为等价**，$h_{\text{CGCS2000}} \approx h_{\text{WGS-84}}$。

### 2.7 各参考面关系示意

下图描述了各参考面之间的几何关系：

![WGS-84椭球高与1985国家高程基面关系示意](/images/2026-02-10-gnss-buoy-wgs84-china-1985-1.webp)

**图 1：大地水准面、似大地水准面与参考椭球面关系示意图**

● **在海面上**: $\zeta \approx N$, 似大地水准面 $\approx$ 大地水准面 $\approx$ 平均海面(近似)

**核心关系**:
1. **$h = H^N + \zeta$** (中国正常高系统)
2. **$h = H_{\text{正高}} + N$** (正高系统, 中国不用)
3. **$H^N = h - \zeta$** (实际转换公式)


**图注**：在中国沿海，高程异常 $\zeta$ 通常为负值（约 **$-20$ 至 $-30\text{ m}$**），意味着似大地水准面低于WGS-84椭球面。因此同一海面点的正常高 $H^N$ 会大于其椭球高 $h$（因为减去一个负数）。

---

## 3 GNSS浮标测量与完整转换流程

### 3.1 GNSS浮标测量原理

GNSS浮标是搭载测量型GNSS接收机/天线的浮体平台。其工作原理为：

1. GNSS高精度定位算法（PPK/PPP/RTK）解算天线相位中心在WGS-84坐标系中的三维位置
2. 获得天线椭球高 $h_{\text{antenna}}(t)$
3. 减去天线至水面的已知偏移量（吃水深度 $d$），得到瞬时海面椭球高：

> **$h_{\text{SSH}}(t) = h_{\text{antenna}}(t) - d$**

GNSS浮标直接测量的物理量是**瞬时海面相对于WGS-84椭球的高度**。这个瞬时值包含多种信号成分：

> **$h_{\text{SSH}}(t) = h_{\text{MSS}} + \eta_{\text{tide}}(t) + \eta_{\text{surge}}(t) + \eta_{\text{wave}}(t) + \varepsilon(t)$**

其中：$h_{\text{MSS}}$ 为平均海面高（大地水准面差距 + 平均海面动力地形），$\eta_{\text{tide}}$ 为天文潮汐信号，$\eta_{\text{surge}}$ 为风暴潮等气象增减水，$\eta_{\text{wave}}$ 为海面波浪振荡，$\varepsilon$ 为测量噪声。

### 3.2 GNSS处理方法与精度

| 方法 | 原理 | 典型垂向精度 | 适用条件 |
|------|------|------------|---------|
| **PPK** | 载波相位差分后处理 | **$1\text{--}2\text{ cm}$** RMSE | 基线 $< 30\text{ km}$ |
| **PPP** | 精密单点定位 | $3\text{--}5\text{ cm}$（收敛30+分钟） | 无基线限制 |
| **RTK** | 实时载波相位差分 | $\sim 2\text{ cm}$ | 基线 $< 20\text{ km}$ |

在青岛多天线GNSS浮标实验中，PPK方法实现了 **$1.12\text{ cm}$ RMSE**（与共址雷达验潮仪对比）。中国近海风电场60天连续观测试验中，PPP方法与压力传感器的相关系数达到 $0.99$。

### 3.3 完整转换流程

以下是从GNSS浮标原始观测到85高程正常高的完整步骤：

![GNSS浮标海面高度转换至85高程流程图](/images/2026-02-10-gnss-buoy-wgs84-china-1985-2.webp)

**图 2：GNSS浮标高程基准转换完整工作流流程图**


### 3.4 各步骤详细说明

**步骤1：GNSS数据处理**

标准GNSS处理中需施加的改正项包括：

| 改正项 | 量级 | 模型 |
|--------|------|------|
| 固体潮位移 | 垂向最大 $\pm 30\text{ cm}$ | IERS 2010规范 |
| 海潮负荷位移 | 沿海可达 $\pm 10\text{ cm}$ | FES2014b + 格林函数 |
| 极潮改正 | $\sim 1\text{ cm}$ | IERS模型 |
| 天线相位中心改正 | $1\text{--}5\text{ mm}$ | IGS ANTEX文件 |

**注意**：GNSS处理中的固体潮和海潮负荷改正是对**测站位置（地壳形变）** 的改正，与海面本身的潮汐信号是不同层面的概念。前者影响GNSS参考站和浮标天线的地固坐标，后者是海面的物理变化。

**步骤4：椭球高转正常高——核心计算**

这是整个转换的关键。给定浮标位置 $(\phi, \lambda)$，从似大地水准面模型中插值得到该点的高程异常 $\zeta$，然后：

> **$H_{1985} = h_{\text{SSH}} - \zeta$**

示例计算（上海附近海域，$121.5^\circ\text{E, } 31.2^\circ\text{N}$）：
- GNSS浮标测得瞬时海面椭球高（1小时平均）：$h = 5.234\text{ m}$
- 该点高程异常（来自似大地水准面模型）：$\zeta = -24.7\text{ m}$
- 计算正常高：**$H_{1985} = 5.234 - (-24.7) = 29.934\text{ m}$**

注：中国东部沿海 $\zeta$ 为负值（似大地水准面在椭球面以下约 $20\text{--}30\text{ m}$），因此正常高数值大于椭球高。

**步骤5：潮汐改正**

GNSS浮标测得的是瞬时海面高度，包含了天文潮、风暴潮和波浪等时变信号。根据应用目标的不同，需要进行相应的潮汐处理：

**目标为瞬时水位**：步骤4的结果 $H_{\text{normal}}(t)$ 即为所求，直接反映该时刻海面相对于85基准面的高度。涨潮时 $H_{\text{normal}}$ 较大，落潮时较小，不需额外改正。

**目标为平均海面**：需去除潮汐和气象信号。方法包括：

- **时间平均法**：理论上需19年（完整沙罗周期）平均；实际最少30天可分离主要分潮
- **潮汐模型预报扣除法**：$h_{\text{residual}}(t) = h_{\text{SSH}}(t) - \eta_{\text{predicted}}(t)$，利用FES2014b等模型预报潮汐
- **调和分析法**：对GNSS浮标时间序列进行调和分析，提取各分潮常数

海面潮汐信号的调和模型为：

> **$\eta(t) = H_0 + \sum_i [f_i \cdot H_i \cdot \cos(\omega_i t + (V_0+u)_i - \kappa_i)]$**

其中 $H_0$ 为平均水位，$H_i$ 为各分潮振幅，$\omega_i$ 为角速度，$\kappa_i$ 为迟角。中国近海以M2分潮（太阴半日潮）为主，渤海、黄海、东海的M2振幅可达 **$1\text{--}3\text{ m}$**。


> **小知识：什么是高程系统？**
> 想象地球是一个不规则的土豆，我们用来定位的“经纬度高度”是针对一个标准椭球面的，这叫几何高。但水往低处流是受重力影响的，为了让测量结果符合物理规律（即水的流向），我们需要一个参考重力场的“基准面”，这就像给地球量身高时，必须统一脚下的起算面。

### 3.5 不同海况下的处理差异

GNSS浮标在涨潮、落潮或平潮时的**数据处理流程完全相同**——GNSS天然捕获瞬时状态。差异在于结果的解读与时间平均策略：

| 应用场景 | 所需处理 | 时间尺度 |
|---------|---------|---------|
| 实时水位监测 | 直接转换 + 基准改正 | 秒至分钟 |
| 潮汐基准面确定 | 调和分析 → 计算各基准面 | 最少1年，理想19年 |
| 海图测深基准 | 参考理论最低潮面 | 多年平均 |
| 海平面趋势分析 | 去潮汐 → 月/年平均海面 | 数十年 |
| 卫星高度计定标 | 星下点瞬时海面高 | 单历元 |

对于短期观测数据的时间平均效果：1分钟平均可消除高频波浪噪声（精度提高至 $\sim 5\text{ mm}$）；10分钟平均使标准差从 $\sim 11\text{ cm}$ 降至 $< 5\text{ cm}$；小时平均与标准验潮站采样可比。

### 3.6 验潮站数据的辅助作用

验潮站在GNSS浮标高程转换中发挥四方面关键作用：

**基准传递**：验潮站水准点通过精密水准测量连接至国家高程网，具有已知的85高程。在验潮站处布设GNSS连续观测站，可获得水准点的椭球高，进而计算当地实测高程异常 $\zeta_{\text{local}} = h_{\text{GNSS}} - H_{\text{leveling}}$，用于校核或修正似大地水准面模型。

**测量验证**：GNSS浮标与共址验潮站同步观测可直接比对水位时间序列。中国实验中二者相关系数达 $0.99$，台湾34站验证的平均偏差为 $-2.5\text{ cm}$，标准差 $3.8\text{ cm}$。

**垂直形变监测**：验潮站GNSS时间序列可揭示地壳沉降/抬升，对分离地面运动与海面变化至关重要。

**基准面推算**：长期验潮记录可精确确定当地各种潮汐基准面（平均海面、理论最低潮面等）与85高程之间的换算关系，这是GNSS浮标在离岸海域无法独立获取的信息。

---

## 4 中国沿海可用的高程异常模型

### 4.1 模型概览

| 模型 | 分辨率 | 东部精度(STD) | 西部精度 | 是否公开 | 状态 |
|------|--------|-------------|---------|---------|------|
| **CQG2000** | $15'$ | $\pm 0.3 \text{ m}$ | $\pm 0.4 \text{ m}$ | 官方控制 | 旧版国家模型 |
| **CNGG2011** | $2'$ | **$\pm 0.07 \text{ m}$** | $\pm 0.14 \text{ m}$ | 官方控制 | 现行国家模型 |
| **EGM2008** | $5'$ ($\sim 9 \text{ km}$) | $\sim 10\text{--}24 \text{ cm}$ | $\sim 20 \text{ cm}$ | **免费** | 全球标准 |
| **XGM2019e** | $2'$ ($\sim 4 \text{ km}$) | 优于EGM2008 | 优于EGM2008 | **免费** | ICGEM可下载 |
| **SGG-UGM-2** | $5'$ | 与EIGEN-6C4相当 | 改善明显 | **免费** | 武汉大学，ICGEM |
| **EIGEN-6C4** | $5'$ | STD $\pm 0.183 \text{ m}$ | 优于EGM2008 | **免费** | 含GOCE数据 |
| **省级精化模型** | $30''\text{--}2.5'$ | **$1\text{--}5 \text{ cm}$** | 部分省可用 | 省级管理 | 各省不同 |

### 4.2 CQG2000

CQG2000（中国似大地水准面2000）由陈俊勇、李建成等于2001年发布，分辨率 $15' \times 15'$，较前代CQG80（$2^\circ \times 2^\circ$，精度 $3\text{--}5\text{ m}$）提高一个数量级。采用移去-恢复法，综合全球重力场模型、陆地重力数据和卫星测高数据。海洋部分利用T/P、Geosat、ERS卫星测高反演的垂线偏差计算。CQG2000属于国家测绘局官方产品，**国际上不公开获取**。

### 4.3 CNGG2011

CNGG2011（中国似大地水准面2011）是CQG2000的升级版，分辨率提升至 **$2' \times 2'$**，采用Stokes-Helmert方法，融合了超过100万个陆地重力观测点、SRTM $7.5''$ 数字高程数据以及649个B等GPS水准点。东部中国精度 $\pm 0.07\text{ m}$，省级平均精度达 $\pm 0.05\text{ m}$（东部省份）。中国的目标是将全国似大地水准面精度提升至厘米级。

### 4.4 EGM2008及其在中国的适用性

EGM2008是目前最广泛使用的全球重力场模型，完整至2159阶次。然而，**EGM2008在中国大陆使用了合成/填充数据**，因为中国未向NGA提供实际地面重力资料，这显著降低了其在中国的精度。

在中国东部平原区精度约 $10\text{ cm}$，全国STD约 $\pm 0.24\text{ m}$（649个GPS水准点检验）。含GOCE数据的模型（EIGEN-6C4、SGG-UGM-2等）在中国的表现优于EGM2008约 $30\text{ cm}$ RMS。

**使用EGM2008时的重要注意事项**：
- EGM2008提供的是大地水准面差距 $N$，而非高程异常 $\zeta$。在海面，$N \approx \zeta$，但在陆地上二者有差异
- EGM2008使用tide-free（无潮）系统，中国正常高需确保潮汐系统一致
- 存在基准面偏差：全球大地水准面模型与中国85基准之间约有 **$\sim 0.29\text{ m}$** 的系统偏差，需用当地GPS水准控制点标定

### 4.5 XGM2019e与SGG-UGM-2

**XGM2019e**（慕尼黑工业大学）分辨率达 $2'$（$\sim 4\text{ km}$），融合GOCO06s卫星模型与NGA $15'$ 重力数据、DTU13测高重力数据。在调查不充分地区（包括中国）表现显著优于EGM2008。

**SGG-UGM-2**（武汉大学）融合GOCE卫星梯度数据、GRACE、测高海洋重力和EGM2008陆地重力，在中国沿海（青岛验证）表现优于EGM2008。该模型可从ICGEM免费获取。

### 4.6 省级精化似大地水准面模型

中国多个省份已建立高精度似大地水准面模型，通过GPS水准数据拟合，精度可达厘米级：

- **深圳市**：$1\text{ km}$ 分辨率，精度 $\pm 1.4\text{ cm}$
- **江苏省**：$2'30''$ 分辨率，平原区优于 $\pm 3.8\text{ cm}$
- **上虞地区**：$1\text{ cm}$ 似大地水准面试验，混合拟合后达亚毫米级（$0.56\text{ mm}$）
- **香港**：HKGEOID-2000，厘米级精度

### 4.7 中国沿海高程异常分布特征

中国东部沿海高程异常（$\zeta$）典型值为负值，即似大地水准面位于WGS-84椭球面以下：

| 海岸区域 | 大致纬度 | 高程异常 $\zeta$ 范围 |
|---------|---------|-------------|
| 渤海/黄海（青岛附近） | $\sim 36^\circ\text{N}$ | $-22$ 至 $-28\text{ m}$ |
| 东海（上海附近） | $\sim 31^\circ\text{N}$ | $-20$ 至 $-25\text{ m}$ |
| 台湾海峡/福建 | $\sim 25^\circ\text{N}$ | $-22$ 至 $-30\text{ m}$ |
| 南海北部（广东/海南） | $\sim 20^\circ\text{N}$ | $-25$ 至 $-33\text{ m}$ |

高程异常在东部沿海变化较为平缓，梯度方向大致朝东，这有利于模型插值精度。

### 4.8 模型选择建议

根据精度需求选择模型的策略如下：

- **分米级（$> 10\text{ cm}$）**：EGM2008或XGM2019e即可满足，适用于概略计算
- **亚分米级（$5\text{--}10\text{ cm}$）**：CNGG2011（东部中国），或EGM2008/SGG-UGM-2配合当地GPS水准拟合
- **厘米级（$1\text{--}5\text{ cm}$）**：省级精化似大地水准面模型，需要当地GPS水准控制点和重力数据
- **亚厘米级（$< 1\text{ cm}$）**：高密度局部混合似大地水准面，需密集GNSS/水准、重力和DEM

---

## 5 开源工具应用

### 5.1 PROJ库——坐标与高程转换核心

PROJ是地理空间坐标转换的开源标准库，支持垂向基准转换。中国相关的EPSG代码包括：

| 系统 | EPSG代码 | 说明 |
|------|---------|------|
| CGCS2000三维 | 4480 | 含椭球高 |
| WGS 84三维 | 4979 | 含椭球高 |
| EGM2008高 | 3855 | 重力相关高 |

**关键限制**：PROJ CDN中**没有**从WGS-84/CGCS2000到中国85高程基准（EPSG:5737）的官方格网文件。因此不能直接一步完成转换，但可以利用EGM2008作为近似。

**命令行示例——WGS-84椭球高转EGM2008高（近似正常高）：**

```bash
# 安装PROJ后启用网络下载格网文件
export PROJ_NETWORK=ON

# WGS-84三维 → WGS-84二维 + EGM2008高度
# 输入格式: 纬度 经度 椭球高
echo "31.2 121.5 5.234" | cs2cs EPSG:4979 EPSG:4326+3855

# 或使用 --3d 标志（PROJ ≥ 9.1）
echo "31.2 121.5 5.234" | cs2cs EPSG:4979 "EPSG:4326+3855" --3d

# 批量转换
cs2cs EPSG:4979 EPSG:4326+3855 < input_wgs84.txt > output_egm2008.txt
```

**PROJ管线（Pipeline）用法——使用自定义似大地水准面格网：**

如果获取了中国似大地水准面模型的GeoTIFF格网文件，可直接加载：

```bash
# 使用自定义似大地水准面格网
echo "121.5 31.2 5.234" | cct \
  +proj=pipeline \
  +step +proj=unitconvert +xy_in=deg +xy_out=rad \
  +step +proj=vgridshift +grids=/path/to/china_quasigeoid.tif +multiplier=1 \
  +step +proj=unitconvert +xy_in=rad +xy_out=deg
```

**格网文件管理**：

```bash
# 从PROJ CDN下载EGM2008格网（76.9 MB）
wget https://cdn.proj.org/us_nga_egm08_25.tif
# 复制到PROJ数据目录
cp us_nga_egm08_25.tif /usr/share/proj/
# 或设置自定义路径
export PROJ_DATA=/path/to/grids
```

### 5.2 pyproj——Python中的PROJ

```python
from pyproj import CRS, Transformer
from pyproj.crs import CompoundCRS

def wgs84_to_approx_normal_height(lon, lat, h_ellip):
    """
    WGS-84椭球高 → 近似正常高（使用EGM2008）
    
    注意：EGM2008提供大地水准面差距N，在海面ζ≈N；
    但与中国85基准存在~0.29m系统偏差，
    精密工作需用当地GPS水准校正。
    """
    src = CRS("EPSG:4979")       # WGS-84三维
    vert = CRS("EPSG:3855")      # EGM2008高
    dst = CompoundCRS("WGS84+EGM2008",
                      components=[src.to_2d(), vert])
    t = Transformer.from_crs(src, dst, always_xy=True)
    _, _, H_approx = t.transform(lon, lat, h_ellip)
    return H_approx

# === 实际计算示例 ===
# 上海附近海域GNSS浮标测量
lon, lat = 121.5, 31.2
h_ellip = 5.234  # WGS-84椭球高(m)

H = wgs84_to_approx_normal_height(lon, lat, h_ellip)
print(f"椭球高: {h_ellip:.3f} m")
print(f"近似正常高(EGM2008): {H:.3f} m")
# 若需更准确，应减去当地基准偏差δ：H_1985 = H - δ
```

```python
# 查询指定位置的大地水准面差距（近似高程异常）
def get_height_anomaly(lon, lat):
    """返回EGM2008大地水准面差距N（在海面≈高程异常ζ）"""
    src = CRS("EPSG:4979")
    dst = CompoundCRS("WGS84+EGM2008",
                      components=[src.to_2d(), CRS("EPSG:3855")])
    t = Transformer.from_crs(src, dst, always_xy=True)
    _, _, h_geoid = t.transform(lon, lat, 0.0)
    return -h_geoid  # N = 0 - h_geoid = -h_geoid

# 中国沿海几个典型位置
locations = {
    "青岛": (120.38, 36.07),
    "上海": (121.47, 31.23),
    "厦门": (118.08, 24.45),
    "广州": (113.26, 23.13),
}
for name, (lon, lat) in locations.items():
    N = get_height_anomaly(lon, lat)
    print(f"{name} ({lat:.2f}°N, {lon:.2f}°E): "
          f"高程异常 ≈ {N:.3f} m")
```

### 5.3 GeographicLib——高精度大地水准面查询

GeographicLib提供GeoidEval工具，支持EGM84/96/2008模型的高精度插值：

```bash
# 安装大地水准面数据
sudo geographiclib-get-geoids best  # 安装egm2008-1等

# 查询单点（输入: 纬度 经度）
echo "31.2 121.5" | GeoidEval -n egm2008-1
# 输出: N(m)  北向梯度  东向梯度

# 批量处理
GeoidEval -n egm2008-1 < coordinates.txt > undulations.txt
```

Python接口（pygeodesy）：

```python
from pygeodesy.geoids import GeoidKarney

# 加载EGM2008 1分格网（需先下载egm2008-1.pgm）
ginterp = GeoidKarney('/path/to/egm2008-1.pgm')

# 查询大地水准面差距
N = ginterp(31.2, 121.5)  # 纬度, 经度
print(f"EGM2008 N = {N:.3f} m")

# 近似高程转换
h_ellip = 5.234
H_approx = h_ellip - N
print(f"近似正常高: {H_approx:.3f} m")
```

### 5.4 GMT/PyGMT——可视化与数据处理

GMT提供EGM2008大地水准面远程数据集 `@earth_geoid`，分辨率从1°到1′可选。

**绘制中国沿海大地水准面（高程异常近似）分布图：**

```bash
# GMT命令行
gmt begin china_geoid png
  # 绘制大地水准面
  gmt grdimage @earth_geoid_02m -R100/135/18/42 -JM18c -Cturbo -B
  # 叠加海岸线
  gmt coast -R -J -W0.5p -N1/0.5p,gray -Df
  # 色标
  gmt colorbar -DJBC+w15c/0.5c -Cturbo -Bxaf -By+l"m"
gmt end
```

**PyGMT绘图：**

```python
import pygmt
from pygmt.datasets import load_earth_geoid

# 加载中国区域EGM2008大地水准面
grid = load_earth_geoid(
    resolution="02m",
    region=[100, 135, 18, 42]
)

fig = pygmt.Figure()
fig.grdimage(grid=grid, region=[100, 135, 18, 42],
             projection="M18c", cmap="turbo", frame=True)
fig.coast(shorelines="0.5p", borders="1/0.5p,gray50")
fig.colorbar(frame=["a5f1", 'y+l"大地水准面差距 (m)"'])
fig.savefig("china_coastal_geoid.png", dpi=300)
```

**沿海岸线提取高程异常剖面：**

```python
import pygmt
import numpy as np

# 沿121°E经线从22°N到42°N提取剖面
lats = np.arange(22, 42, 0.05)
lons = np.full_like(lats, 121.0)

track = pygmt.grdtrack(
    grid="@earth_geoid_02m",
    points=np.column_stack([lons, lats]),
    newcolname="geoid"
)

fig = pygmt.Figure()
fig.plot(x=lats, y=track["geoid"].values,
         projection="X15c/8c",
         region=[22, 42, -35, -15],
         pen="1.5p,blue",
         frame=["xa5f1+l纬度(°N)",
                "ya5f1+l高程异常(m)", "WSne"])
fig.savefig("coastal_geoid_profile.png", dpi=300)
```

### 5.5 潮汐预报工具

**UTide（Python调和分析）：**

```python
import utide
import numpy as np
from matplotlib.dates import date2num

# 对GNSS浮标水位时间序列进行调和分析
# times: datetime数组, elevations: 水位数组(m)
lat = 36.07  # 青岛纬度

coef = utide.solve(
    date2num(times),
    elevations,
    lat=lat,
    method='ols',
    conf_int='linear',
    Rayleigh_min=0.95
)

# 输出主要分潮
for name, amp, phase in zip(coef.name, coef.A, coef.g):
    if amp > 0.05:
        print(f"{name}: 振幅={amp:.4f} m, 迟角={phase:.1f}°")

# 预报潮汐
prediction = utide.reconstruct(
    date2num(prediction_times), coef
)
```

**pyTMD（多模型潮汐预报）：**

```python
import pyTMD
import numpy as np
from datetime import datetime

# 支持TPXO9、FES2014、FES2022、GOT模型
lat = np.array([36.07])  # 青岛
lon = np.array([120.38])

# 预报指定时刻的海洋潮汐
tide_h = pyTMD.predict.map(
    lon, lat,
    pyTMD.time.convert_datetime(
        datetime(2026, 1, 15, 0, 0, 0),
        epoch=(1992, 1, 1, 0, 0, 0)
    ),
    model='TPXO9-atlas-v5',
    directory='/path/to/TPXO9/',
    type='z'  # 水位
)
print(f"预报潮位: {tide_h[0]:.4f} m")
```

**PyFES（FES2014/FES2022）：**

```python
import pyfes
import numpy as np
import datetime

# 初始化FES2014海潮模型
handler = pyfes.Handler(
    "ocean", "memory",
    '/path/to/ocean_tide.ini'
)

lat = np.array([36.07])
lon = np.array([120.38])
dates = np.array([datetime.datetime(2026, 1, 15, 12, 0)])

tide, lp, _ = handler.calculate(lon, lat, dates)
total_tide = tide + lp  # 海潮 + 长周期平衡潮
print(f"青岛潮位预报: {total_tide[0]:.4f} m")
```

### 5.6 完整工作流Python代码示例

```python
"""
完整示例：GNSS浮标椭球高 → 1985国家高程基准正常高
使用EGM2008作为似大地水准面近似
"""
import numpy as np
from pyproj import CRS, Transformer
from pyproj.crs import CompoundCRS

# ====== 输入参数 ======
lon = 121.5       # 经度(°E)
lat = 31.2        # 纬度(°N)
h_antenna = 6.845 # 天线椭球高(m), PPK解算结果
d_draft = 0.610   # 天线至水面偏移(m)
delta_tilt = 0.003  # 姿态改正(m)
datum_bias = 0.29   # 85基准与EGM2008的近似系统偏差(m)

# ====== Step 1-2: 归算至海面 ======
h_ssh = h_antenna - d_draft + delta_tilt
print(f"海面椭球高 h_SSH = {h_ssh:.3f} m")

# ====== Step 3: WGS-84 ≈ CGCS2000（差异可忽略）======
h_cgcs = h_ssh  # 直接使用

# ====== Step 4: 椭球高 → 近似正常高 ======
src = CRS("EPSG:4979")
dst = CompoundCRS("WGS84+EGM2008",
                  components=[src.to_2d(), CRS("EPSG:3855")])
t = Transformer.from_crs(src, dst, always_xy=True)
_, _, H_egm2008 = t.transform(lon, lat, h_cgcs)

# 施加85基准偏差改正（粗略值，精确值需当地校核）
H_1985_approx = H_egm2008 - datum_bias

print(f"EGM2008近似正常高 = {H_egm2008:.3f} m")
print(f"85高程(含基准偏差改正) ≈ {H_1985_approx:.3f} m")
print(f"注意: 此结果精度约±20cm，精密工程需用中国国家模型")

# ====== Step 5: 潮汐改正示例（使用UTide）======
# 若需平均海面，需从H_1985时间序列中去除潮汐分量
# H_MSL = mean(H_1985(t)) 或 H_1985(t) - eta_tide(t)
```

---

## 6 误差分析与精度评估

### 6.1 误差源与典型量级

GNSS浮标海面高度转换至85高程的误差来源可分为五大类：

**GNSS定位误差**是基础误差源。PPK短基线（$< 10\text{ km}$）垂向精度为 **$1\text{--}2\text{ cm}$**，PPP为 **$3\text{--}5\text{ cm}$**。主要贡献来自残余对流层延迟（$1\text{--}3\text{ cm}$）、多路径效应（海面附近可达 $1\text{--}5\text{ cm}$）和电离层残差。

**浮标专有误差**包括波浪引起的垂向高频运动（可通过时间平均消除）、浮标倾斜导致的天线高度偏差（通常 $\leq 1\text{ cm}$，青岛实验证实在 $1\text{ cm}$ 以内）、动态浮力变化引起的系统偏差（Bass海峡研究识别出 $8.5\text{ mm}$ 系统误差）、以及天线至水面偏移的标定不确定性（$0.5\text{--}2\text{ cm}$）。

**似大地水准面模型误差**是多数情况下的最大误差源。EGM2008在中国东部约 **$10\text{--}24\text{ cm}$**，CNGG2011为 **$5\text{--}7\text{ cm}$**，省级精化模型可达 **$1\text{--}5\text{ cm}$**。沿海过渡带因卫星测高数据质量退化而精度下降，距海岸 $15\text{--}25\text{ km}$ 内的测高重力精度显著降低。

**潮汐模型误差**因海域而异。在深水区（$> 200\text{ m}$）各分潮RMS约 $0.7\text{--}1.9\text{ cm}$；浅水区（$< 200\text{ m}$）增至 $1.2\text{--}5.6\text{ cm}$。在杭州湾、台湾海峡等复杂浅水区域，不同模型间M2分潮差异可达 **$15\text{--}30\text{ cm}$**。对于中国东部边缘海，EOT20模型总体最优（RSS约 $11\text{ cm}$），FES2014b次之。

**系统性偏差**不容忽视，主要包括：全球大地水准面模型与85基准面的系统偏差（约 $0.29\text{ m}$）、潮汐系统不一致性（tide-free与mean-tide等）、以及历元不一致（GNSS观测历元与85基准定义历元的差异）。

### 6.2 综合误差预算

| 误差分量 | 典型值($1\sigma$) | 最优值 |
|---------|-----------|-------|
| GNSS定位（椭球高） | $2\text{--}5\text{ cm}$ | $1\text{--}2\text{ cm}$ (PPK) |
| 天线-水面偏移与姿态 | $0.5\text{--}2\text{ cm}$ | $0.5\text{ cm}$ |
| 似大地水准面模型（EGM2008） | $10\text{--}24\text{ cm}$ | — |
| 似大地水准面模型（CNGG2011） | $5\text{--}7\text{ cm}$ | — |
| 似大地水准面模型（省级精化） | $1\text{--}5\text{ cm}$ | $1\text{--}3\text{ cm}$ |
| 潮汐改正（若需要） | $1\text{--}10\text{ cm}$ | $1\text{--}3\text{ cm}$ (深水) |
| WGS-84/CGCS2000转换 | $< 1\text{ cm}$ | 可忽略 |
| **总和RSS（EGM2008方案）** | **$\sim 15\text{--}25\text{ cm}$** | — |
| **总和RSS（国家模型方案）** | **$\sim 7\text{--}10\text{ cm}$** | — |
| **总和RSS（省级精化方案）** | **$\sim 3\text{--}6\text{ cm}$** | **$\sim 2\text{--}4\text{ cm}$** |

### 6.3 精度评估方法

**与验潮站对比**：在已知85高程的验潮站附近部署GNSS浮标进行同步观测（最少6小时，理想情况下覆盖完整潮汐周期），计算RMSE、平均偏差和相关系数。典型精度指标：RMSE $1\text{--}4\text{ cm}$（配置良好的系统）。

**GPS/水准点检核**：将GNSS测得的椭球高通过似大地水准面模型转换为正常高后，与国家水准网中已知正常高的GPS/水准控制点比较。中国拥有649个B等和1908个高质量GPS/水准点可用于检核。

**内部一致性检验**：部署双浮标对比（识别系统误差），或采用GPS/BDS/多系统分别解算后互相验证，以及前向/后向Kalman滤波比较。

**调和分析对比**：对GNSS浮标水位序列进行调和分析提取分潮常数，与已知潮汐常数对比，检验水位测量的系统性精度。

---


> **小知识：什么是 1985 国家高程基准？**
> 这是我国法定的海拔起点，其“零点”是基于青岛大港验潮站从 1952 年到 1979 年近 28 年的平均海面观测值计算出来的。它就像是全国高度测量的一把“标准尺子”，所有的山峰高度和海平面高度，最终都要通过这把尺子来衡量。

## 7 工程实践指南

### 7.1 易混淆概念与常见错误

**错误1：混淆正高与正常高**。中国使用正常高（$H = h - \zeta$），而非正高（$H = h - N$）。在海面上二者差异极小，但在内陆工程中可能产生分米级偏差。务必确认使用的是高程异常 $\zeta$ 而非大地水准面差距 $N$。

**错误2：忽略基准偏差**。直接将EGM2008计算结果等同于85高程。EGM2008与85基准存在约 $0.29\text{ m}$ 的系统偏差，必须通过当地GPS/水准控制点标定消除。

**错误3：潮汐系统不一致**。EGM2008采用tide-free系统，而中国正常高可能在mean-tide或zero-tide系统下。混用不同潮汐系统可引入数厘米偏差。

**错误4：忽视历元差异**。GNSS坐标通常在ITRF2014当前历元下，而CGCS2000参考历元为2000.0。中国大陆板块运动约 $2\text{--}3\text{ cm}$/年，严格工程应施加板块运动改正。

### 7.2 工程操作检查清单

在实施GNSS浮标高程转换项目时，建议按以下清单逐项确认：

- 浮标天线至水面偏移量已精确标定（部署前实验室测定 + 现场验证）
- GNSS处理采用了精密星历和钟差产品（PPK/PPP）
- 已施加固体潮、海潮负荷、极潮等位移改正
- 似大地水准面模型适用于作业区域且精度满足工程要求
- 模型潮汐系统与85高程系统一致
- 若使用全球模型，已通过当地GPS/水准控制点标定系统偏差
- 数据质量控制已实施（PDOP < 6，模糊度固定率 > 95%，粗差剔除）
- 已与独立数据源（验潮站、压力传感器）进行了交叉验证
- 报告中明确标注了所使用的高程系统、基准面和似大地水准面模型

### 7.3 不同精度需求的推荐方案

**概略测量（精度 $> 20\text{ cm}$）**：使用PPP定位 + EGM2008大地水准面模型，无需当地控制点，适用于海洋科学调查、卫星高度计初步定标。

**工程测量（精度 $5\text{--}10\text{ cm}$）**：使用PPK定位（基线 $< 30\text{ km}$） + CNGG2011或SGG-UGM-2模型配合当地GPS/水准拟合，适用于海上风电场工程、海岸带监测。

**精密测量（精度 $< 5\text{ cm}$）**：使用PPK短基线 + 省级精化似大地水准面模型 + 共址验潮站验证，适用于验潮站基准建立、高精度海平面监测、卫星高度计精密定标。

### 7.4 中国近海潮汐模型推荐

| 海域 | 推荐模型 | 备注 |
|------|---------|------|
| 渤海 | FES2014b | TPXO9在此区域振幅误差较大 |
| 黄海、东海 | EOT20 | RSS约 $11\text{ cm}$，总体最优 |
| 近岸浅水区 | NAO.99Jb（区域模型） | 离岸站RSS约 $12.6\text{ cm}$ |
| 南海（深水） | FES2014 | RMS $0.7\text{--}1.9\text{ cm}$/分潮 |
| 南海（浅水） | FES2014 | RMS $1.2\text{--}5.6\text{ cm}$/分潮 |

---

## 8 结论与展望

GNSS浮标椭球高向85高程基准的转换，本质上是将GNSS的几何测量成果通过重力场模型桥接至物理高程系统的过程。**似大地水准面模型是整个转换链中精度瓶颈最突出的环节**——GNSS定位精度已达 $1\text{--}2\text{ cm}$，但公开可用的全球似大地水准面模型在中国的精度仅为 $10\text{--}24\text{ cm}$。选择合适的模型并配合当地GPS/水准控制点进行拟合，是工程实践中提升精度最有效的手段。

三个值得关注的技术趋势可能改变未来实践：第一，GOCE卫星重力数据的持续利用（SGG-UGM-2等模型已比EGM2008有明显改善），未来NGA计划于2028年发布的新一代EGM有望大幅提升中国区域精度；第二，中国正推进全国似大地水准面向厘米级精度迈进，这将直接缩小转换误差；第三，多频多系统GNSS（GPS+BDS+Galileo+GLONASS）和PPP-RTK技术的成熟，将使浮标定位精度进一步提升至亚厘米级。

对于当前工程应用，最关键的建议是：**始终通过共址验潮站或近岸GPS/水准控制点对转换结果进行独立验证**。再精密的模型也无法替代实地检核。在最优配置下，GNSS浮标测量的海面高度可以 **$\pm 3\text{--}5\text{ cm}$** 的精度转换至中国1985国家高程基准，这一精度水平已能满足大多数海洋工程测量需求。
