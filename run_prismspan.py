import multiprocessing as mp

from prismspan.main import main


if __name__ == "__main__":
    mp.freeze_support()
    main()
