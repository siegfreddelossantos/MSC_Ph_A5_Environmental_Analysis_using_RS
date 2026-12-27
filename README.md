# MSC_Ph_A5_Environmental_Analysis_using_RS

**Group:** MSC.Ph
**Course:** Environmental Programming

**Team members**
- Codera, Joana Camille (r1129333)
- Delos Santos, Siegfred (r1131652)
- Molina, Marelle (r1130546)
 
## What this project does
Using Sentinel-2 images and land cover maps of two locations (35MPT and 35MQS), the programme
calculates the area of each land cover class, NDVI and SAVI maps for every image, their averages,
and the NDVI and SAVI time series of each land cover class.

## Files
| File or folder | Contents |
|---|---|
| `NDVI_SAVI_Land_Cover_Analysis.ipynb` | Jupyter Notebook: user manual, explanations and results |
| `main.py` | The same code as one Python script |
| `environment.yml` | The Python packages needed (conda environment) |
| `Setup_Instructions.txt` | How to install the environment and run the notebook |
| `Land_Cover_images/`, `Optical_images/` | Input data |

## How to run
1. `conda env create -f environment.yml`
2. `conda activate ndvi_project`
3. `jupyter lab`, then open the notebook and run all cells

See `Setup_Instructions.txt` for details. Results are written to a new folder `Output`.
