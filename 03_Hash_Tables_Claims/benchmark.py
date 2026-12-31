import statistics
import time

from main import audit, synthetic_events


def run():
    for n in (1000, 3000, 6000):
        data = synthetic_events(n)
        expected = audit(data, optimized=False)
        assert audit(data) == expected
        timings = []
        for optimized in (False, True):
            samples = []
            for _ in range(3):
                t = time.perf_counter()
                audit(data, optimized=optimized)
                samples.append(time.perf_counter() - t)
            timings.append(statistics.median(samples))
        print(
            f"{len(data):>6} events: scan {timings[0]:.6f}s | hash {timings[1]:.6f}s | ratio {timings[0] / timings[1]:.2f}x"
        )


if __name__ == "__main__":
    run()
