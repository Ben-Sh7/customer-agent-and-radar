"""Glue: run an app on old and new versions, compare, cluster, and return everything."""

from __future__ import annotations

from dataclasses import dataclass

from radar.adapters import BotAdapter
from radar.appio import App
from radar.clients import ModelClient
from radar.cluster import Cluster, cluster_differences
from radar.compare import Difference, Judge, find_differences
from radar.runner import Result, run_bot, run_inputs
from radar.verify import Verification, verify_cluster


@dataclass(frozen=True)
class Comparison:
    app: str
    old_name: str
    new_name: str
    old_results: list[Result]
    new_results: list[Result]
    differences: list[Difference]
    clusters: list[Cluster]
    verifications: list[Verification]  # aligned with clusters; empty if not requested


def compare_versions(
    app: App,
    old_client: ModelClient,
    new_client: ModelClient,
    judge_client: ModelClient,
    new_prompt: str | None = None,
    workers: int = 8,
    verify: bool = False,
    n_probes: int = 5,
) -> Comparison:
    old_results = run_inputs(old_client, app.prompt, app.inputs, workers)
    new_results = run_inputs(new_client, new_prompt or app.prompt, app.inputs, workers)
    differences = find_differences(old_results, new_results, Judge(judge_client))
    clusters = cluster_differences(differences, judge_client)
    judge = Judge(judge_client)
    verifications = (
        [
            verify_cluster(
                c,
                judge_client,
                old_client,
                new_client,
                judge,
                app.prompt,
                new_prompt or app.prompt,
                n_probes,
            )
            for c in clusters
        ]
        if verify
        else []
    )
    return Comparison(
        app.name,
        old_client.name,
        new_client.name,
        old_results,
        new_results,
        differences,
        clusters,
        verifications,
    )


def compare_bot(
    app: App,
    old_bot: BotAdapter,
    new_bot: BotAdapter,
    old_model: str,
    new_model: str,
    judge_client: ModelClient,
    new_prompt: str | None = None,
    workers: int = 8,
) -> Comparison:
    """Same comparison, but the inputs go to a real bot (with tools and retrieval).

    The old side uses the bot's own default system prompt. The new side sends a system prompt only
    when ``new_prompt`` differs from the app's baseline ``prompt.txt`` (a snapshot of the bot's
    default, made with ``support-agent prompt``), so a no-change control sends none.
    """
    override = new_prompt if new_prompt and new_prompt.strip() != app.prompt.strip() else None
    old_results = run_bot(old_bot, old_model, app.inputs, None, workers)
    new_results = run_bot(new_bot, new_model, app.inputs, override, workers)
    differences = find_differences(old_results, new_results, Judge(judge_client))
    clusters = cluster_differences(differences, judge_client)
    return Comparison(
        app.name, old_model, new_model, old_results, new_results, differences, clusters, []
    )
