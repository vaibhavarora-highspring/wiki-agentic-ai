import csv
import os
from pyvis.network import Network

# Paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
CSV_PATH = os.path.join(DATA_DIR, "output.csv")
BACKEND_DIR = os.path.join(BASE_DIR, "backend")
OUTPUT_HTML = os.path.join(BACKEND_DIR, "company_graph.html")


def load_results_from_csv(csv_path):
    """Load extraction results from CSV"""
    results = {}
    
    if not os.path.exists(csv_path):
        print(f"⚠️ CSV not found: {csv_path}")
        return results
    
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            company = row.get('Company', '').strip()
            if not company:
                continue
            
            # Remove 'Company' key and store rest as attributes
            attributes = {k: v for k, v in row.items() if k != 'Company'}
            results[company] = attributes
    
    print(f"📊 Loaded {len(results)} companies from CSV")
    return results


def build_graph_from_csv(csv_path, output_path):
    """Build graph from CSV file"""
    results = load_results_from_csv(csv_path)
    
    if not results:
        print("⚠️ No data to visualize")
        return
    
    net = Network(
        height="900px",
        width="100%",
        bgcolor="#ffffff",
        font_color="#111827",
        directed=True
    )

    # Physics tuning
    net.barnes_hut(
        gravity=-20000,
        central_gravity=0.3,
        spring_length=220,
        spring_strength=0.02,
        damping=0.09,
        overlap=0
    )

    # Visual options
    net.set_options("""
    {
      "nodes": {
        "font": {
          "size": 14,
          "face": "Inter"
        }
      },
      "edges": {
        "font": {
          "size": 10,
          "align": "middle"
        },
        "smooth": {
          "type": "dynamic"
        }
      },
      "physics": {
        "stabilization": {
          "iterations": 200
        }
      }
    }
    """)

    # Build graph
    for company, attributes in results.items():
        # Company node (anchor)
        net.add_node(
            company,
            label=company,
            shape="dot",
            size=35,
            color="#22c55e"  # green
        )

        for attr, value in attributes.items():
            if not value or value in ["None", "Not Available", "", "N/A"]:
                continue

            # Normalize list values
            if isinstance(value, list):
                values = value
            else:
                values = [value]

            for v in values:
                v = str(v).strip()
                if not v or v in ["None", "Not Available", "", "N/A"]:
                    continue

                # Attribute value node
                net.add_node(
                    v,
                    label=v,
                    shape="dot",
                    size=15,
                    color="#3b82f6"  # blue
                )

                # Edge with explicit relationship
                net.add_edge(
                    company,
                    v,
                    label=attr,
                    color="rgba(148,163,184,0.6)",
                    arrows="to"
                )

    # Save graph
    net.write_html(output_path)
    print(f"✅ Graph built successfully: {os.path.abspath(output_path)}")


if __name__ == "__main__":
    build_graph_from_csv(CSV_PATH, OUTPUT_HTML)