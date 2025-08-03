import curses

def main(stdscr):
    # Clear screen
    stdscr.clear()

    # Main loop
    while True:
        stdscr.addstr(0, 0, "Welcome to LazySlurm! Press 'q' to quit.")
        key = stdscr.getch()

        if key == ord('q'):
            break

if __name__ == "__main__":
    curses.wrapper(main)

