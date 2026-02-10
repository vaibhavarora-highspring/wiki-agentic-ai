# import csv
# import os
# from pyvis.network import Network


# CSV_PATH = "../data/output.csv"   # adjust if needed
# OUTPUT_HTML = "company_graph.html"


# def build_graph_from_csv(csv_path, output_html):
#     net = Network(
#         height="900px",
#         width="100%",
#         bgcolor="#ffffff",
#         font_color="#111827",
#         directed=True
#     )

#     # Physics tuned for clarity (same as final version)
#     net.barnes_hut(
#         gravity=-20000,
#         central_gravity=0.3,
#         spring_length=220,
#         spring_strength=0.02,
#         damping=0.09,
#         overlap=0
#     )

#     net.set_options("""
#     {
#       "nodes": {
#         "font": {
#           "size": 14,
#           "face": "Inter"
#         }
#       },
#       "edges": {
#         "font": {
#           "size": 10,
#           "align": "middle"
#         },
#         "smooth": {
#           "type": "dynamic"
#         }
#       },
#       "physics": {
#         "stabilization": {
#           "iterations": 200
#         }
#       }
#     }
#     """)

#     with open(csv_path, newline="", encoding="utf-8") as f:
#         reader = csv.DictReader(f)

#         for row in reader:
#             company = row["Company"]

#             # Company node
#             net.add_node(
#                 company,
#                 label=company,
#                 shape="dot",
#                 size=35,
#                 color="#22c55e"
#             )

#             for attr, value in row.items():
#                 if attr == "Company":
#                     continue

#                 if not value or value in ["None", "Not Available"]:
#                     continue

#                 # Handle list-like strings safely
#                 values = [value]
#                 if value.startswith("[") and value.endswith("]"):
#                     try:
#                         values = eval(value)
#                     except Exception:
#                         values = [value]

#                 for v in values:
#                     v = str(v).strip()
#                     if not v:
#                         continue

#                     net.add_node(
#                         v,
#                         label=v,
#                         shape="dot",
#                         size=15,
#                         color="#3b82f6"
#                     )

#                     net.add_edge(
#                         company,
#                         v,
#                         label=attr,
#                         color="rgba(148,163,184,0.6)",
#                         arrows="to"
#                     )

#     net.write_html(output_html)
#     print(f"✅ Graph rebuilt safely at: {os.path.abspath(output_html)}")


# if __name__ == "__main__":
#     build_graph_from_csv(CSV_PATH, OUTPUT_HTML)
