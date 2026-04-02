# ESPlace: Fast Macro Placement Using Evolution Strategy with Partial Evaluation

This repository contains the Python code for ESPlace. With partial evaluation-guided early stopping and partial module reposition, ESPlace achieves significant improvements over previous methods.

## Requirements

- numpy
- matplotlib

## File structure

`placedb.py` and `read_benchmark` are borrowed from [BBOPlace-miniBench](https://github.com/lamda-bbo/BBOPlace-miniBench).

## Usage

First, set up the environment as specified, then download the [ISPD2005](sslocal://flow/file_open?url=https%3A%2F%2Fdrive.google.com%2Fdrive%2Ffolders%2F1MVIOZp2rihzIFK3C_4RqJs-bUv1TW2YT&flow_extra=eyJsaW5rX3R5cGUiOiJjb2RlX2ludGVycHJldGVyIn0=) and [ICCAD2015](sslocal://flow/file_open?url=https%3A%2F%2Fdrive.google.com%2Ffile%2Fd%2F1JEC17FmL2cM8BEAewENvRyG6aWxH53mX%2Fview&flow_extra=eyJsaW5rX3R5cGUiOiJjb2RlX2ludGVycHJldGVyIn0=) benchmark datasets from Google Drive and extract them into the benchmarks directory.

To run ESPlace on chip $adaptec1$ with random seed 2023, including 300 rounds of initialization random search and a 40% reposition rate within 60 minutes, run the following code:

```
python main.py --dataset adaptec1 --seed 2023 --init_round 300 --run_time 60 --repos_ratio 0.4
```
