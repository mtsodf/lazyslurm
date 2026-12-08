# LazySlurm

LazySlurm is a terminal-based Slurm management tool built with Python and curses, inspired by LazyGit for Git.

## Features
- View and manage jobs
- Explore nodes and partitions
- Intuitive terminal interface

## Installation
```bash
git clone https://github.com/your-repo/lazyslurm.git
cd lazyslurm
pip install -r requirements.txt
pip install --no-deps .
```

## Usage
```bash
lazyslurm
lazyslurm --cluster reservatorio
lazyslurm -M reservatorio
```

Without `--cluster`, Slurm uses its normal default cluster. The option selects a
single cluster for job and partition queries and job cancellation. Cluster
selection is independent of SSH execution configured with `LAZYSLURM_REMOTE`,
`LAZYSLURM_USER`, and `LAZYSLURM_KEYFILE`.

## Contributing
Contributions are welcome! Please fork this repository and submit a pull request.

## License
MIT License

