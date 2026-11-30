### Q1. Net revenue by product category by quarter

| Category | Quarter | Net revenue (INR) |
|---|---:|---:|
| Cooling | Q1 | 17,682,253.66 |
| Cooling | Q2 | 39,817,692.01 |
| Cooling | Q3 | 18,745,121.46 |
| Cooling | Q4 | 14,216,083.00 |
| Heating | Q1 | 14,964,386.40 |
| Heating | Q2 | 3,400,356.67 |
| Heating | Q3 | 4,080,414.40 |
| Heating | Q4 | 19,573,106.89 |
| Home Care | Q1 | 16,202,259.17 |
| Home Care | Q2 | 11,053,242.08 |
| Home Care | Q3 | 13,289,123.17 |
| Home Care | Q4 | 21,470,497.02 |
| Kitchen | Q1 | 32,130,168.68 |
| Kitchen | Q2 | 33,872,213.54 |
| Kitchen | Q3 | 37,080,390.54 |
| Kitchen | Q4 | 49,457,254.28 |
| Personal Care | Q1 | 8,253,739.89 |
| Personal Care | Q2 | 7,282,921.79 |
| Personal Care | Q3 | 7,753,604.43 |
| Personal Care | Q4 | 9,576,365.43 |
| Water | Q1 | 17,013,699.87 |
| Water | Q2 | 18,242,302.10 |
| Water | Q3 | 21,064,238.16 |
| Water | Q4 | 15,333,629.61 |

**Business reading:** Kitchen recorded the highest revenue, peaking in Q4, while cooling peaked in Q2, indicating different seasonal revenue patterns across categories.

### Q2. Top 5 customers by 2025 net revenue

| Customer ID | Customer Name | Net Revenue (INR) |
|---|---|---:|
| C0300 | Nexa Commerce | 52,491,165.94 |
| C0140 | UrbanCart Online | 50,005,954.12 |
| C0012 | ShopNest Marketplace | 45,022,345.59 |
| C0018 | BazaarKart | 39,072,825.54 |
| C0290 | DealDukaan | 36,121,894.28 |

**Business reading:** The top five customers contribute substantial revenue, indicating potential customer concentration risk. Revenue share is not included in the supplied output.

### Q3. Monthly net revenue by customer region and month-over-month growth

| Region | Month | Net Revenue (INR) | MoM Growth (%) | Flag |
|---|---:|---:|---:|---|
| East | 1 | 1,835,055.48 | — | |
| East | 2 | 1,238,371.63 | -32.52 | LARGEST DROP |
| East | 3 | 1,621,111.95 | 30.91 | |
| East | 4 | 1,714,007.36 | 5.73 | |
| East | 5 | 1,698,693.90 | -0.89 | |
| East | 6 | 1,668,816.99 | -1.76 | |
| East | 7 | 1,707,335.85 | 2.31 | |
| East | 8 | 1,534,060.50 | -10.15 | |
| ... | ... | ... | ... | |
| National | 8 | 22,451,977.26 | -4.73 | |

*Output snippet shown; remaining rows omitted.*

**Business reading:** The East region recorded the largest monthly revenue decline in February, falling 32.52% from January. December represents a partial month (1–28 December).

### Q4. Stockout rate by warehouse in 2025

| Warehouse | Stockout Rate (%) |
|---|---:|
| NorthStar Mumbai DC | 16.55 |
| NorthStar Delhi-NCR DC | 16.03 |
| NorthStar Chennai DC | 13.45 |
| NorthStar Hyderabad DC | 12.18 |
| NorthStar Kolkata DC | 11.54 |
| NorthStar Bengaluru DC | 10.91 |

**Business reading:** Mumbai and Delhi-NCR have the highest stockout rates, indicating greater inventory availability issues compared with other warehouses.

### Q5. Products with return rates above twice the company-wide rate

| Product ID | Product Name | Return Rate (%) |
|---|---|---:|
| P031 | RO Water Purifier 7L | 22.50 |

**Business reading:** RO Water Purifier 7L has a 22.50% return rate, making it a high-return product that warrants investigation into product quality, delivery damage and customer expectations.

### Q6A. Count of overstock and critical SKU-warehouse combinations

| Overstock Count (DOI > 90) | Critical Count (DOI < 7) |
|---:|---:|
| 25 | 49 |

**Business reading:** There are 25 overstocked and 49 critically stocked SKU-warehouse combinations, indicating simultaneous excess inventory and availability risks across the network.

### Q6B. Top overstock offenders

| Product ID | Warehouse ID | On-hand Units | Shipped Units | DOI |
|---|---|---:|---:|---:|
| P033 | W05 | 39 | 1 | 1092.00 |
| P033 | W02 | 64 | 3 | 597.33 |
| P033 | W03 | 38 | 2 | 532.00 |
| P033 | W06 | 17 | 2 | 238.00 |
| P022 | W01 | 89 | 11 | 226.55 |

**Business reading:** P033 is the most significant overstock concern, appearing across four warehouses with extremely high days of inventory.

### Q6C. Top critical inventory offenders

| Product ID | Warehouse ID | On-hand Units | Shipped Units | DOI |
|---|---|---:|---:|---:|
| P007 | W02 | 0 | 151 | 0.00 |
| P007 | W06 | 0 | 108 | 0.00 |
| P008 | W01 | 0 | 61 | 0.00 |
| P008 | W02 | 0 | 72 | 0.00 |
| P007 | W01 | 0 | 193 | 0.00 |

**Business reading:** P007 and P008 have zero on-hand inventory in the listed warehouses despite recorded recent shipments, indicating immediate replenishment risks.

### Q6D. SKU-warehouse combinations with stock but no sales

| Product ID | Warehouse ID | On-hand Units |
|---|---|---:|
| P016 | W02 | 93 |
| P025 | W05 | 22 |

**Business reading:** These combinations hold 115 units with no recorded sales in the last 28 days, making them candidates for stock redistribution or further demand review.

### Q6E. Count of SKU-warehouse combinations with stock but no sales

| Stock Without Sales Count |
|---:|
| 2 |

**Business reading:** Two SKU-warehouse combinations have inventory on hand but no sales during the last 28 days.

### Q7A. Count of SKUs in each ABC class

| ABC Class | SKU Count |
|---|---:|
| A | 24 |
| B | 8 |
| C | 8 |

**Business reading:** Class A contains 24 of the 40 SKUs, representing the highest revenue-contributing products under the ABC classification.

### Q7B. Class A SKUs

| Product ID | Product Name | Net Revenue (INR) | Cumulative Revenue (%) |
|---|---|---:|---:|
| P031 | RO Water Purifier 7L | 31,578,170.08 | 6.99 |
| P014 | Air Fryer 4L Digital | 25,391,119.07 | 12.62 |
| P012 | Mixer Grinder 500W 3 Jar | 24,469,923.06 | 18.04 |
| P013 | Mixer Grinder 750W 4 Jar | 23,488,366.20 | 23.24 |
| P006 | Air Cooler 50L | 22,274,861.29 | 28.17 |
| P003 | Ceiling Fan 1200mm Energy-Saver | 20,443,612.83 | 32.70 |
| P032 | UV Water Purifier 6L | 18,386,454.90 | 36.77 |
| P005 | Air Cooler 30L | 16,824,338.52 | 40.49 |
| P030 | Air Purifier Large | 16,462,322.84 | 44.14 |
| P021 | OTG Oven 20L | 14,331,399.89 | 47.31 |
| P029 | Air Purifier Compact | 13,628,548.83 | 50.33 |
| P001 | Table Fan 400mm | 11,268,511.26 | 52.83 |
| P023 | Food Processor 600W | 11,000,571.03 | 55.26 |

*Note: The supplied output is a snippet showing 13 of the 24 Class A SKUs.*

**Business reading:** P031 is the largest revenue contributor, followed by P014, P012 and P013. These products should receive priority attention in inventory planning because of their contribution to 2025 net revenue.

### Q8. Vendor performance: lead-time gap and stockout weeks

| Rank | Vendor ID | Vendor Name | Contracted Lead Time (Days) | Avg. Actual Lead Time (Days) | Lead-Time Gap (%) | Stockout Weeks | Reported On-Time (%) |
|---:|---|---|---:|---:|---:|---:|---:|
| 1 | V03 | Shenzhen Brightway Electronics | 40 | 52.60 | 31.50 | 149 | 95.00 |
| 2 | V09 | Vikram Heating Solutions | 10 | 10.80 | 8.00 | 143 | 96.00 |
| 3 | V11 | Tokai Precision Co. | 28 | 30.20 | 7.86 | 90 | 97.00 |
| 4 | V04 | Kaveri Home Tech | 12 | 13.00 | 8.33 | 64 | 96.00 |
| 5 | V08 | Orbit Kitchenware | 11 | 11.90 | 8.18 | 54 | 95.00 |
| 6 | V06 | Guangdong Hengda Appliances | 42 | 52.50 | 25.00 | 43 | 90.00 |
| 7 | V10 | Zenith Personal Care | 12 | 13.00 | 8.33 | 36 | 93.00 |
| 8 | V02 | Sunrise Appliances Co. | 14 | 15.10 | 7.86 | 20 | 92.00 |
| 9 | V07 | PureFlow Aquatech | 14 | 15.10 | 7.86 | 19 | 94.00 |
| 10 | V01 | Aarav Electricals Pvt Ltd | 10 | 10.80 | 8.00 | 18 | 94.00 |
| 11 | V05 | Himalaya Cooling Systems | 9 | 9.70 | 7.78 | 9 | 93.00 |
| 12 | V12 | Lotus Motors & Fans | 8 | 8.60 | 7.50 | 7 | 96.00 |

**Business reading:** Shenzhen Brightway Electronics has the largest lead-time gap (31.50%) and the highest number of stockout weeks (149). Guangdong Hengda Appliances also has a substantial lead-time gap of 25%. Reported on-time percentages remain high across vendors (90–97%) despite these delays and stockout records. This suggests that reported on-time performance should not be treated as independently verified evidence of delivery reliability; actual lead times and stockout outcomes provide important additional signals.

### Q9A. Warehouse utilisation on 28 December 2025

| Warehouse | Total Stock | Capacity (Units) | Utilisation (%) |
|---|---:|---:|---:|
| NorthStar Bengaluru DC | 4,920 | 4,000 | 123.00 |

**Business reading:** Bengaluru DC is operating at 123% of its stated capacity, exceeding the warehouse capacity threshold and requiring attention to inventory allocation or capacity planning.

### Q9B. Warehouse utilisation on 5 October 2025

*No result rows.*

### Q10A. Count of customers at risk and total H1 revenue

| Customers at Risk | Total H1 Revenue at Risk (INR) |
|---:|---:|
| 26 | 6,702,898.57 |

**Business reading:** 26 customers generated revenue during H1 2025 but placed no orders of any status in Q4 2025, representing ₹67.03 lakh in historical H1 revenue at risk.

### Q10B. Top 5 customers by H1 revenue

| Customer ID | Customer Name | H1 Revenue (INR) |
|---|---|---:|
| C0115 | Agarwal & Sons Distributors | 1,633,722.52 |
| C0011 | Mehta & Sons Distributors | 891,881.44 |
| C0025 | Patel & Sons Distributors | 808,130.31 |
| C0064 | Bose & Sons Distributors | 611,494.08 |
| C0167 | Kulkarni & Sons Distributors | 523,094.52 |

**Business reading:** Agarwal & Sons Distributors is the largest customer in the at-risk group, contributing approximately ₹16.34 lakh in H1 revenue. These customers are candidates for targeted retention and re-engagement. The revenue figure represents historical revenue, not confirmed future revenue loss.