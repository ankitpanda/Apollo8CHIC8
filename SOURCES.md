# Apollo 8 photographs

NASA Johnson Space Center, 70 mm magazine 16/A. The four JPEGs represent three exposures. The Apollo Flight Journal file is another version of frame 2650. It supplies a comparison for the same exposure and adds no independent time measurement.

## Verify or recover the images

Run these commands from the repository root with Python 3. The script uses only the standard library.

| Command | Action |
| --- | --- |
| `python fetch_scans.py --check` | Verify all four files in `images/` offline. |
| `python fetch_scans.py` | Verify existing files and download any missing files. |

The script checks both the byte count and SHA-256 before saving a download. It leaves existing files untouched and exits with a nonzero status if any check or retrieval fails. If an existing file fails verification, preserve it under another name before retrying. Keep the JPEGs in their original orientation. Rotating, cropping or resaving them changes the checksums.

## Archive records and downloads

The [Project Apollo Archive album](https://www.flickr.com/photos/projectapolloarchive/albums/72157659068651638/) identifies the NASA photographs as unprocessed 1,800 dpi film scans. The three 4,400 × 4,600 links below point to separate JPEGs on a [public mirror](https://dsl.one.pl/dupa/NASA_Apollo_Project_mirror/). For the 2,992 × 2,992 version, open the [Apollo Flight Journal entry for frame 2650](https://apollojournals.org/afj/ap08fj/photos/16-a.html#:~:text=AS08-16-2650) and select the high-resolution JPEG. For recovery the downloader uses this repository’s raw GitHub files, which must match the hashes below. The archive links are provided for independent sourcing.

| Filename | Pixels (width × height) | Bytes | SHA-256 of the reference JPEG |
| --- | ---: | ---: | --- |
| [AS08-16-2650.jpg](https://dsl.one.pl/dupa/NASA_Apollo_Project_mirror/AS08-16-2650.jpg) | 4400 × 4600 | 1,819,840 | `1a69d6675098ab44e63aadfc2f6656844faf69b969241303d741247bbe46df75` |
| [AS08-16-2651.jpg](https://dsl.one.pl/dupa/NASA_Apollo_Project_mirror/AS08-16-2651.jpg) | 4400 × 4600 | 1,819,102 | `c7b5c6fc8a69d97202e213df197d9739a5054aa31efc24c790fa2ab936bd9050` |
| [AS08-16-2652.jpg](https://dsl.one.pl/dupa/NASA_Apollo_Project_mirror/AS08-16-2652.jpg) | 4400 × 4600 | 1,814,506 | `eb3d958560bf23f5d8cfa62436d41effb9ac40f12b9619f074034d4d14a10760` |
| [as08-16-2650hr.jpg](https://apollojournals.org/afj/ap08fj/photos/16-a.html#:~:text=AS08-16-2650) | 2992 × 2992 | 2,562,229 | `2bda1c609cfe526049d0fd95efdf5606d20173d29ec48a635ab9ec4a41f00c32` |

For manual retrieval, save the files in `images/` using the exact filenames above and run the offline check. A different archive copy can show the same scene at the same dimensions and still differ in compression or metadata.
