from plumbum import local

# Define the squeue format to include only necessary fields
SQUEUE_FORMAT = "--format=%.18i %.20P %.20j %.20u %.2t %.10M %.10l %.34R %D %L"

# Functions to interact with Slurm commands


def squeue(me=True):

    args = "--me" if me else ""
    squeue_return = local.cmd.squeue[SQUEUE_FORMAT, args]()
    print(squeue_return)
    return parse_squeue_output(squeue_return)


def parse_squeue_output(output):
    lines = output.splitlines()
    headers = lines[0].split()
    jobs = []
    for line in lines[1:]:
        values = line.split()
        job = dict(zip(headers, values))
        jobs.append(job)
    return jobs


def scancel(job_id):
    """
    Cancel a job using its job ID.

    :param job_id: The ID of the job to cancel.
    :return: True if the job was successfully cancelled, False otherwise.
    """
    try:
        local.cmd.scancel[job_id]()
        return True
    except Exception as e:
        print(f"Failed to cancel job {job_id}: {e}")
        return False



print(squeue())
