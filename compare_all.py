import gc
import process_file
from utils import available_models, is_cached, load_model, memory_derived_ctx
from utils_helpers import short_model_name, next_free_path
import nonthink
import settings

REQUEST_LINE = "Prompt to process with all cached models: "

def cached_models():
    return [m for m in available_models() if is_cached(m)]

def read_single_segment():
    with open(settings.INPUT_FILE, "r", encoding="utf-8") as infile:
        text = infile.read().strip("\n")
    return [text.split("\n")] if text.strip() else []

def run_model(model, segments, base_max_tokens, outfile):
    name = short_model_name(model)
    print(f"\n{name}")
    settings.MAX_TOKENS = base_max_tokens
    nonthink.ask(model, confirm=False)
    process_file.configure_token_cap(model)
    n_ctx = memory_derived_ctx(model, process_file.longest_prompt_tokens(model, segments, False))
    print(f"Using context window of {n_ctx} tokens.")
    llm = load_model(model, c_ntx=n_ctx)
    try:
        nonthink.prepare(llm)
        process_file.check_segments_fit(llm, segments, False)
        outfile.write(name + "\n")
        outfile.flush()
        process_file.process_segments(llm, segments, outfile, False)
        outfile.write("\n")
        outfile.flush()
    finally:
        llm.close()
        del llm
        gc.collect()

def main():
    models_to_run = cached_models()
    if not models_to_run:
        print("No cached models found.")
        return
    segments = read_single_segment()
    if not segments:
        print("No input segments.")
        return
    print(f"{len(models_to_run)} cached models will be run.")
    request = input(REQUEST_LINE)
    settings.REQUEST = request
    base_max_tokens = settings.MAX_TOKENS
    output_path = next_free_path(settings.OUTPUT_FILE_TEMPLATE)
    print(f"Writing output to {output_path}.")
    with open(output_path, "x", encoding="utf-8") as outfile:
        for model in models_to_run:
            try:
                run_model(model, segments, base_max_tokens, outfile)
            except (Exception, SystemExit) as error:
                print(f"Skipping {short_model_name(model)}: {error!r}")

if __name__ == "__main__":
    main()
