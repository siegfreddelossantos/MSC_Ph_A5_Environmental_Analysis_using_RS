# Environmental Programming - Project 5
# Land cover, NDVI and SAVI from Sentinel-2 images
#
# HOW TO RUN: put this file next to the folders "Land_Cover_images" and
# "Optical_images", and run it from that folder. Results go to the folder "Output".
#
# Lines that print "CHECK" show a value we can verify. If a CHECK is wrong,
# the bug is in that step or in a function that the step uses.


import os                                      # folders and file names
import warnings
import numpy as np                             # array calculations
import pandas as pd                            # tables and dates
import matplotlib.pyplot as plt                # figures
from matplotlib.colors import to_rgb           # colour code -> (red, green, blue)
from matplotlib.patches import Patch           # coloured boxes in the legend
from osgeo import gdal                         # read and write .tif images

gdal.UseExceptions()                           # clear error if an image cannot be opened
warnings.filterwarnings("ignore", message="Mean of empty slice")   # pixels that are always cloudy


# %% STEP 0 - SETTINGS

main_folder = os.getcwd()                      # the folder you run the code from
landcover_folder = os.path.join(main_folder, "Land_Cover_images")
optical_folder = os.path.join(main_folder, "Optical_images")
output_folder = os.path.join(main_folder, "Output")

pixel_size_m = 10                              # int: pixels are 10 m x 10 m
red_band = 1                                   # int: band number of RED
nir_band = 2                                   # int: band number of NIR
reflectance_scale = 10000                      # int: the images store reflectance x 10000
figure_dpi = 600                               # int: resolution of the JPEG figures

# Legend of the ESA CCI Sentinel-2 prototype land cover map of Africa (2016),
# the data set named in the metadata of the land cover .tif files.
class_codes = {"Trees": 1, "Shrubs": 2, "Grassland": 3, "Cropland": 4,
               "Flooded vegetation": 5, "Sparse vegetation": 6, "Bare areas": 7,
               "Built-up areas": 8, "Snow and ice": 9, "Open water": 10}

class_colours = {"Trees": "#1B7837", "Shrubs": "#A6761D", "Grassland": "#A6D854",
                 "Cropland": "#F2B134", "Flooded vegetation": "#1FB5A6",
                 "Sparse vegetation": "#D9C9A3", "Bare areas": "#8C8C8C",
                 "Built-up areas": "#D7301F", "Snow and ice": "#C9B8E8", "Open water": "#2B6CB0"}


# %% STEP 1 - FUNCTIONS

def find_tif_files(folder):
    """Return a sorted list of the .tif file names in a folder."""
    tif_files = []
    for file_name in sorted(os.listdir(folder)):
        if file_name.endswith(".tif"):
            tif_files.append(file_name)
    return tif_files


def get_date(file_name):
    """Return the first date in a file name: '20210601T080609_..._T35MPT.tif' -> 2021-06-01."""
    for part in file_name.split("_"):
        if part[:8].isdigit():
            return pd.to_datetime(part[:8], format="%Y%m%d")


def read_band(file_path, band_number):
    """Return one band of a .tif image as a 2D array."""
    image = gdal.Open(file_path)
    return image.GetRasterBand(band_number).ReadAsArray()


def read_reflectance(file_path, band_number):
    """Return one band as reflectance (0 to 1). Pixels without a value (clouds) are NaN."""
    reflectance = read_band(file_path, band_number).astype("float32") / reflectance_scale
    reflectance[reflectance <= 0] = np.nan
    return reflectance


def calculate_ndvi(file_path):
    """Task 4: read an image and calculate NDVI."""
    red = read_reflectance(file_path, red_band)
    nir = read_reflectance(file_path, nir_band)
    return (nir - red) / (nir + red)


def calculate_savi(file_path):
    """Task 4: read an image and calculate SAVI."""
    red = read_reflectance(file_path, red_band)
    nir = read_reflectance(file_path, nir_band)
    return (nir - red) / (nir + red + 0.5) * 1.5


def mean_of_class(index_map, landcover, class_name):
    """Return the mean NDVI or SAVI of the pixels of one land cover class, without clouds."""
    class_pixels = index_map[landcover == class_codes[class_name]]
    return np.nanmean(class_pixels)


def save_tiff(index_map, example_file, output_file):
    """Save a 2D array as a .tif, with the same coordinates as an example image."""
    example = gdal.Open(example_file)
    rows, columns = index_map.shape
    image = gdal.GetDriverByName("GTiff").Create(output_file, columns, rows, 1, gdal.GDT_Float32)
    image.SetGeoTransform(example.GetGeoTransform())       # position and pixel size
    image.SetProjection(example.GetProjection())           # coordinate system
    image.GetRasterBand(1).SetNoDataValue(np.nan)
    image.GetRasterBand(1).WriteArray(index_map)
    image = None                                           # close the file: this saves it


def get_extent_km(file_path):
    """Return [left, right, bottom, top] of an image in km, for the axes of the map figure."""
    image = gdal.Open(file_path)
    left, pixel_width, _, top, _, pixel_height = image.GetGeoTransform()
    right = left + image.RasterXSize * pixel_width
    bottom = top + image.RasterYSize * pixel_height        # pixel_height is negative
    return [left / 1000, right / 1000, bottom / 1000, top / 1000]


# %% STEP 2 - OUTPUT FOLDERS AND LAND COVER MAPS

figure_folder = os.path.join(output_folder, "Figures")
table_folder = os.path.join(output_folder, "Tables")
daily_folder = os.path.join(output_folder, "Daily_maps")
average_folder = os.path.join(output_folder, "Average_maps")
for folder in [figure_folder, table_folder, daily_folder, average_folder]:
    os.makedirs(folder, exist_ok=True)         # no error if the folder already exists

landcover_maps = {}                            # location -> 2D array of class codes
extents = {}                                   # location -> map extent in km
for file_name in find_tif_files(landcover_folder):
    location = file_name[:-4].split("_")[-1]   # 'LandCover_35MPT.tif' -> '35MPT'
    file_path = os.path.join(landcover_folder, file_name)
    landcover_maps[location] = read_band(file_path, 1)
    extents[location] = get_extent_km(file_path)
    print("CHECK", location, "rows and columns:", landcover_maps[location].shape,
          "class codes:", np.unique(landcover_maps[location]))


# %% STEP 3 - TASK 1: FIGURE OF THE LAND COVER MAPS

figure, axes = plt.subplots(1, len(landcover_maps), figsize=(10, 6.5), squeeze=False)
legend_boxes = {}                              # class name -> coloured box
for number, location in enumerate(landcover_maps):
    landcover = landcover_maps[location]
    rows, columns = landcover.shape
    colour_image = np.ones((rows, columns, 3))                 # white image: red, green, blue
    for class_name in class_codes:
        class_pixels = landcover == class_codes[class_name]    # True where this class is
        if np.sum(class_pixels) > 0:
            colour = class_colours[class_name]
            colour_image[class_pixels] = to_rgb(colour)
            legend_boxes[class_name] = Patch(color=colour, label=class_name)
    ax = axes[0, number]
    ax.imshow(colour_image, extent=extents[location], interpolation="nearest")
    ax.set_title(f"Land cover, tile {location}", fontweight="bold")
    ax.set_xlabel("Easting (km)")
    ax.set_ylabel("Northing (km)")
figure.legend(handles=list(legend_boxes.values()), title="Land cover class",
              loc="lower center", ncol=4, frameon=False)
figure.tight_layout(rect=[0, 0.13, 1, 1])      # leave space for the legend
figure.savefig(os.path.join(figure_folder, "Task1_LandCover_maps.jpg"), dpi=figure_dpi)
plt.close(figure)
print("Task 1 done")


# %% STEP 4 - TASK 2: AREA OF EACH LAND COVER CLASS

pixel_area_km2 = pixel_size_m * pixel_size_m / 1000000
area_rows = []                                 # one dictionary per row of the table
for location in landcover_maps:
    landcover = landcover_maps[location]
    total_pixels = np.sum(landcover > 0)       # code 0 means "no data"
    for class_name in class_codes:
        pixel_count = np.sum(landcover == class_codes[class_name])
        if pixel_count > 0:                    # skip classes that are not in this map
            area_rows.append({"location": location, "land_cover": class_name,
                              "area_km2": pixel_count * pixel_area_km2,
                              "area_percent": 100 * pixel_count / total_pixels})
landcover_table = pd.DataFrame(area_rows).set_index(["location", "land_cover"])
print("Task 2 done")
print("CHECK the percentages add up to 100:")
print(landcover_table.groupby("location").sum())


# %% STEP 5 - TASK 3: ONE PIE CHART PER LOCATION

for location in landcover_maps:
    areas = landcover_table.loc[location]
    colours = []
    labels = []
    for class_name in areas.index:
        area_km2 = areas.loc[class_name, "area_km2"]
        area_percent = areas.loc[class_name, "area_percent"]
        colours.append(class_colours[class_name])
        labels.append(f"{class_name}: {area_km2:.2f} km² ({area_percent:.1f}%)")
    figure, ax = plt.subplots(figsize=(9, 5))
    ax.pie(areas["area_km2"], colors=colours, startangle=90, counterclock=False)
    ax.legend(labels, title="Land cover class", loc="center left", bbox_to_anchor=(1, 0.5), frameon=False)
    ax.set_title(f"Land cover area, tile {location}", fontweight="bold")
    figure.savefig(os.path.join(figure_folder, f"Task3_PieChart_{location}.jpg"),
                   dpi=figure_dpi, bbox_inches="tight")
    plt.close(figure)
print("Task 3 done")


# %% STEP 6 - TASKS 4, 5, 6, 7 AND 9: NDVI AND SAVI

series_rows = []                               # one dictionary per location, class and date
for location in landcover_maps:
    landcover = landcover_maps[location]
    class_names = landcover_table.loc[location].index          # the classes in this map
    ndvi_maps = []                             # all NDVI maps of this location
    savi_maps = []                             # all SAVI maps of this location

    for file_name in find_tif_files(optical_folder):
        if location not in file_name:
            continue                           # image of the other location: skip it
        file_path = os.path.join(optical_folder, file_name)
        date = get_date(file_name)

        # Tasks 4 and 5: calculate the maps of this date and save them
        ndvi = calculate_ndvi(file_path)
        savi = calculate_savi(file_path)
        ndvi_maps.append(ndvi)
        savi_maps.append(savi)
        date_text = date.strftime("%Y%m%d")
        save_tiff(ndvi, file_path, os.path.join(daily_folder, f"NDVI_{location}_{date_text}.tif"))
        save_tiff(savi, file_path, os.path.join(daily_folder, f"SAVI_{location}_{date_text}.tif"))

        # Task 9: mean of each class on this date
        for class_name in class_names:
            series_rows.append({"location": location, "land_cover": class_name, "date": date,
                                "NDVI": mean_of_class(ndvi, landcover, class_name),
                                "SAVI": mean_of_class(savi, landcover, class_name)})

    # Task 6: average of all dates, pixel by pixel (nanmean ignores clouds)
    average_ndvi = np.nanmean(ndvi_maps, axis=0)
    average_savi = np.nanmean(savi_maps, axis=0)
    save_tiff(average_ndvi, file_path, os.path.join(average_folder, f"NDVI_average_{location}.tif"))
    save_tiff(average_savi, file_path, os.path.join(average_folder, f"SAVI_average_{location}.tif"))

    # Task 7: mean of each class in the average maps, as new columns of the table
    for class_name in class_names:
        row = (location, class_name)
        landcover_table.loc[row, "mean_NDVI"] = mean_of_class(average_ndvi, landcover, class_name)
        landcover_table.loc[row, "mean_SAVI"] = mean_of_class(average_savi, landcover, class_name)

    print("CHECK", location, "number of dates:", len(ndvi_maps))
    print("CHECK", location, "average NDVI is between -1 and 1:",
          round(float(np.nanmin(average_ndvi)), 2), "to", round(float(np.nanmax(average_ndvi)), 2))
print("Tasks 4, 5, 6 and 7 done")


# %% STEP 7 - TASK 8: EXPORT THE TABLE

landcover_table.to_csv(os.path.join(table_folder, "Task8_LandCover_NDVI_SAVI.csv"))
landcover_table.to_excel(os.path.join(table_folder, "Task8_LandCover_NDVI_SAVI.xlsx"))
print("Task 8 done")
print("CHECK trees have the highest NDVI and open water is negative:")
print(landcover_table.round(3).to_string())


# %% STEP 8 - TASK 9: TIME SERIES TABLE

time_series = pd.DataFrame(series_rows).set_index(["location", "land_cover", "date"]).sort_index()
print("Task 9 done")
print("CHECK number of rows = locations x classes x dates:", len(time_series))
print(time_series.head())


# %% STEP 9 - TASK 10: ONE TIME SERIES FIGURE PER LOCATION

for location in landcover_maps:
    figure, axes = plt.subplots(2, 1, figsize=(10, 7), sharex=True)
    for class_name in landcover_table.loc[location].index:
        class_series = time_series.loc[(location, class_name)].dropna()        # skip cloudy dates
        colour = class_colours[class_name]
        axes[0].plot(class_series.index, class_series["NDVI"], marker=".", color=colour, label=class_name)
        axes[1].plot(class_series.index, class_series["SAVI"], marker=".", color=colour, label=class_name)
    axes[0].set_title(f"Mean NDVI and SAVI per land cover class, tile {location}", fontweight="bold")
    axes[0].set_ylabel("Mean NDVI")
    axes[1].set_ylabel("Mean SAVI")
    axes[1].set_xlabel("Date")
    axes[0].grid(linestyle=":")
    axes[1].grid(linestyle=":")
    axes[0].legend(title="Land cover class", loc="upper left", bbox_to_anchor=(1, 1), frameon=False)
    figure.autofmt_xdate()                     # tilt the dates so they do not overlap
    figure.savefig(os.path.join(figure_folder, f"Task10_TimeSeries_{location}.jpg"),
                   dpi=figure_dpi, bbox_inches="tight")
    plt.close(figure)
print("Task 10 done")
print("All results are in:", output_folder)
