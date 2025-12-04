"""
Flask Backend API for Warwick CS Paper Visualization
"""

from flask import Flask, jsonify, request
from flask_cors import CORS
import pandas as pd
import os
from pathlib import Path

app = Flask(__name__)
CORS(app)  # Enable CORS for React frontend

# Data directory
DATA_DIR = Path(__file__).parent / 'data'

# Global data cache
data_cache = {}


def load_data():
    """Load all data files into memory on startup"""
    print("Loading data files...")

    try:
        # Load citation network
        citation_nodes_path = DATA_DIR / 'citation_nodes.csv'
        citation_edges_path = DATA_DIR / 'citation_edges.csv'

        if citation_nodes_path.exists():
            data_cache['citation_nodes'] = pd.read_csv(citation_nodes_path)
            print(f"✅ Loaded {len(data_cache['citation_nodes'])} citation nodes")

        if citation_edges_path.exists():
            data_cache['citation_edges'] = pd.read_csv(citation_edges_path)
            print(f"✅ Loaded {len(data_cache['citation_edges'])} citation edges")

        # Load collaboration network
        author_nodes_path = DATA_DIR / 'author_nodes.csv'
        collab_edges_path = DATA_DIR / 'collaboration_edges.csv'

        if author_nodes_path.exists():
            data_cache['author_nodes'] = pd.read_csv(author_nodes_path)
            print(f"✅ Loaded {len(data_cache['author_nodes'])} author nodes")

        if collab_edges_path.exists():
            data_cache['collaboration_edges'] = pd.read_csv(collab_edges_path)
            print(f"✅ Loaded {len(data_cache['collaboration_edges'])} collaboration edges")

        # Load timeline
        timeline_path = DATA_DIR / 'timeline.csv'
        if timeline_path.exists():
            data_cache['timeline'] = pd.read_csv(timeline_path)
            print(f"✅ Loaded {len(data_cache['timeline'])} timeline records")

        # Load full papers data for additional info
        papers_path = DATA_DIR / 'warwick_papers.csv'
        if papers_path.exists():
            data_cache['papers'] = pd.read_csv(papers_path)
            print(f"✅ Loaded {len(data_cache['papers'])} papers")

        print("✅ All data loaded successfully!")
        return True

    except Exception as e:
        print(f"❌ Error loading data: {e}")
        import traceback
        traceback.print_exc()
        return False


@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'data_loaded': len(data_cache) > 0,
        'available_endpoints': [
            '/api/health',
            '/api/networks/citation',
            '/api/networks/collaboration',
            '/api/timeline',
            '/api/stats'
        ]
    })


@app.route('/api/networks/citation', methods=['GET'])
def get_citation_network():
    """
    Get citation network data
    Query params:
    - limit: Maximum number of nodes (default: all, max: 2000)
    - min_citations: Minimum citation count (default: 0)
    """
    try:
        if 'citation_nodes' not in data_cache or 'citation_edges' not in data_cache:
            return jsonify({'error': 'Citation network data not loaded'}), 404

        nodes_df = data_cache['citation_nodes'].copy()
        edges_df = data_cache['citation_edges'].copy()

        # Apply filters
        limit = request.args.get('limit', type=int)
        min_citations = request.args.get('min_citations', type=int, default=0)

        # Cap limit at 2000 to prevent performance issues
        MAX_LIMIT = 2000
        if limit and limit > MAX_LIMIT:
            limit = MAX_LIMIT

        # Filter nodes by minimum citations
        if min_citations > 0:
            nodes_df = nodes_df[nodes_df['citations'] >= min_citations]

        # Apply limit
        if limit and limit > 0:
            # Take top N most cited papers
            nodes_df = nodes_df.nlargest(limit, 'citations')

        # Filter edges to only include nodes in the filtered set
        node_ids = set(nodes_df['id'].values)
        edges_df = edges_df[
            edges_df['source'].isin(node_ids) &
            edges_df['target'].isin(node_ids)
        ]

        # Convert to JSON format
        nodes = nodes_df.to_dict('records')
        edges = edges_df.to_dict('records')

        return jsonify({
            'nodes': nodes,
            'edges': edges,
            'stats': {
                'total_nodes': len(nodes),
                'total_edges': len(edges),
                'avg_citations': float(nodes_df['citations'].mean()) if len(nodes) > 0 else 0
            }
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/networks/collaboration', methods=['GET'])
def get_collaboration_network():
    """
    Get author collaboration network data
    Query params:
    - limit: Maximum number of nodes (default: all, max: 1000)
    - min_collaborations: Minimum collaboration count (default: 0)
    """
    try:
        if 'author_nodes' not in data_cache or 'collaboration_edges' not in data_cache:
            return jsonify({'error': 'Collaboration network data not loaded'}), 404

        nodes_df = data_cache['author_nodes'].copy()
        edges_df = data_cache['collaboration_edges'].copy()

        # Apply filters
        limit = request.args.get('limit', type=int)
        min_collaborations = request.args.get('min_collaborations', type=int, default=0)

        # Cap limit at 1000 for collaboration network
        MAX_LIMIT = 1000
        if limit and limit > MAX_LIMIT:
            limit = MAX_LIMIT

        # Filter edges by minimum collaboration count
        if min_collaborations > 0:
            edges_df = edges_df[edges_df['weight'] >= min_collaborations]

        # Get authors who have collaborations
        collab_authors = set(edges_df['author1'].values) | set(edges_df['author2'].values)
        nodes_df = nodes_df[nodes_df['id'].isin(collab_authors)]

        # Apply limit - take most productive authors
        if limit and limit > 0:
            nodes_df = nodes_df.nlargest(limit, 'paper_count')
            node_ids = set(nodes_df['id'].values)
            edges_df = edges_df[
                edges_df['author1'].isin(node_ids) &
                edges_df['author2'].isin(node_ids)
            ]

        # Convert to JSON format
        nodes = nodes_df.to_dict('records')
        edges = edges_df.to_dict('records')

        return jsonify({
            'nodes': nodes,
            'edges': edges,
            'stats': {
                'total_nodes': len(nodes),
                'total_edges': len(edges),
                'avg_paper_count': float(nodes_df['paper_count'].mean()) if len(nodes) > 0 else 0,
                'avg_collaboration_weight': float(edges_df['weight'].mean()) if len(edges) > 0 else 0
            }
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/timeline', methods=['GET'])
def get_timeline():
    """
    Get publication timeline data
    """
    try:
        if 'timeline' not in data_cache:
            return jsonify({'error': 'Timeline data not loaded'}), 404

        timeline_df = data_cache['timeline'].copy()

        # Convert to JSON format
        timeline = timeline_df.to_dict('records')

        return jsonify({
            'timeline': timeline,
            'stats': {
                'total_papers': int(timeline_df['count'].sum()),
                'years': int(timeline_df['year'].max() - timeline_df['year'].min() + 1),
                'avg_per_year': float(timeline_df['count'].mean())
            }
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Get overall statistics"""
    try:
        stats = {}

        if 'papers' in data_cache:
            papers_df = data_cache['papers']
            stats['papers'] = {
                'total': len(papers_df),
                'avg_citations': float(papers_df['citation_count'].mean()),
                'avg_team_size': float(papers_df['team_size'].mean()),
                'year_range': [int(papers_df['year'].min()), int(papers_df['year'].max())],
                'top_cited': papers_df.nlargest(5, 'citation_count')[['paperid', 'year', 'citation_count', 'doi']].to_dict('records')
            }

        if 'citation_nodes' in data_cache:
            stats['citation_network'] = {
                'nodes': len(data_cache['citation_nodes']),
                'edges': len(data_cache.get('citation_edges', []))
            }

        if 'author_nodes' in data_cache:
            stats['collaboration_network'] = {
                'nodes': len(data_cache['author_nodes']),
                'edges': len(data_cache.get('collaboration_edges', []))
            }

        return jsonify(stats)

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/paper/<paper_id>', methods=['GET'])
def get_paper_details(paper_id):
    """Get detailed information about a specific paper"""
    try:
        if 'papers' not in data_cache:
            return jsonify({'error': 'Papers data not loaded'}), 404

        papers_df = data_cache['papers']

        # Convert paper_id to appropriate type
        try:
            paper_id = int(paper_id)
        except ValueError:
            pass

        paper = papers_df[papers_df['paperid'] == paper_id]

        if len(paper) == 0:
            return jsonify({'error': 'Paper not found'}), 404

        paper_dict = paper.iloc[0].to_dict()

        return jsonify(paper_dict)

    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    # Load data on startup
    if not load_data():
        print("⚠️  Warning: Some data files could not be loaded")
        print(f"Make sure data files are in: {DATA_DIR}")

    # Run the app
    print("\n" + "="*80)
    print("🚀 Starting Flask Backend API")
    print("="*80)
    print(f"API will be available at: http://localhost:5000")
    print(f"Try: http://localhost:5000/api/health")
    print("="*80 + "\n")

    app.run(debug=True, host='0.0.0.0', port=5000)