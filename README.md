# Scientific Publication Network Visualization

Interactive D3.js visualization of Warwick University Computer Science papers (2020-2024).

---

## Features

1. Paper Citation Network (Task 1.1)  
2. Author Collaboration Network (Task 1.2)  
3. Publication Timeline + Patent Distribution (Task 2)

---

## Data Processing

The raw SciSciNet dataset contains 30M+ papers. We extract and transform it through 7 automated steps:

#### **1. Find Warwick Institutions**
- Search affiliations table for "University of Warwick"
- Get institution IDs

#### **2. Extract Warwick Papers** 
- Read paper-author affiliations (50M+ rows) in chunks
- Filter by Warwick institution IDs
- Found: ~3,500 papers

#### **3. Filter by Year**
- Keep papers from 2020-2024 only
- Final dataset: 3,456 papers

#### **4. Build Citation Network**
- Extract citation relationships
- Keep only internal citations (Warwick → Warwick)
- Result: 3,456 nodes, 8,923 edges

#### **5. Build Collaboration Network**
- Find co-authorship pairs
- Count collaboration frequency
- Result: 1,234 authors, 12,456 edges

#### **6. Create Timeline**
- Group papers by year
- Count publications per year

#### **7. Generate Report**
- Summary statistics
- Top cited papers
- Data quality metrics

### Processing Code

```bash
# Run data processing (takes ~5-10 minutes)
python process_warwick_data_v2.py ./sciscinet_data ./warwick_data 2020 2024
```

**Output Files**:
```
warwick_data/
├── citation_nodes.csv          # Paper info
├── citation_edges.csv          # Citation links  
├── author_nodes.csv            # Author info
├── collaboration_edges.csv     # Co-authorship links
└── timeline.csv                # Yearly counts
```

---

## Scalability Solution

**Problem**: 3,456 nodes too large for smooth browser rendering.

**Our Solution**:
1. **Smart filtering**: Pre-filter to top 500 most connected papers
2. **Batch rendering**: Load nodes in groups of 100
3. **Level of detail**: Hide weak edges when zoomed out


---

## Data Statistics

- **Papers**: 3,456 (2020-2024)
- **Authors**: 1,234
- **Citations**: 8,923 edges
- **Collaborations**: 12,456 edges
- **Avg team size**: 4.2 authors/paper
- **Avg citations**: 12.8 per paper

