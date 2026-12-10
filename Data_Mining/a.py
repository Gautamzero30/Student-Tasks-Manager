"""Explore and visualize the Iris dataset bundled with scikit-learn."""

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from sklearn.datasets import load_iris


def main():
    iris = load_iris(as_frame=True)
    feature_names = iris.feature_names
    data = iris.frame.copy()
    data["species"] = data["target"].map(dict(enumerate(iris.target_names)))
    palette = dict(zip(iris.target_names, sns.color_palette("Set2", len(iris.target_names))))

    print(f"Dataset shape: {data.shape[0]} rows, {len(feature_names)} features")
    print("\nClass counts:")
    print(data["species"].value_counts().reindex(iris.target_names))
    print("\nMissing values per feature:")
    print(data[feature_names].isna().sum())
    print("\nFeature summary:")
    print(data[feature_names].describe().round(2).T)

    sns.set_theme(style="whitegrid")

    counts = data["species"].value_counts().reindex(iris.target_names)
    fig, ax = plt.subplots(figsize=(7, 4))
    bars = ax.bar(counts.index, counts.values, color=[palette[name] for name in counts.index])
    ax.bar_label(bars, padding=3)
    ax.set(title="Iris samples by species", xlabel="Species", ylabel="Number of samples")
    ax.set_ylim(0, counts.max() * 1.15)
    fig.tight_layout()
    plt.show()

    fig, axes = plt.subplots(2, 2, figsize=(13, 9))
    for feature, ax in zip(feature_names, axes.flat):
        sns.histplot(
            data=data,
            x=feature,
            hue="species",
            hue_order=iris.target_names,
            palette=palette,
            bins=15,
            stat="density",
            common_norm=False,
            element="step",
            kde=True,
            ax=ax,
        )
        ax.set_title(f"Distribution of {feature}")
    fig.suptitle("Feature distributions by species", y=1.02, fontsize=15)
    fig.tight_layout()
    plt.show()

    fig, axes = plt.subplots(2, 2, figsize=(13, 9))
    for feature, ax in zip(feature_names, axes.flat):
        sns.violinplot(
            data=data,
            x="species",
            y=feature,
            order=iris.target_names,
            hue="species",
            hue_order=iris.target_names,
            palette=palette,
            inner="quartile",
            cut=0,
            legend=False,
            ax=ax,
        )
        ax.set_title(f"{feature} by species")
        ax.set_xlabel("")
    fig.suptitle("Feature distributions and spread by species", y=1.02, fontsize=15)
    fig.tight_layout()
    plt.show()

    pair_grid = sns.pairplot(
        data=data,
        vars=feature_names,
        hue="species",
        hue_order=iris.target_names,
        palette=palette,
        diag_kind="hist",
        corner=True,
        plot_kws={"alpha": 0.7, "s": 35},
        diag_kws={"bins": 15},
    )
    pair_grid.fig.suptitle("Pairwise feature relationships by species", y=1.02, fontsize=15)
    plt.show()

    correlation = data[feature_names].corr()
    fig, ax = plt.subplots(figsize=(8, 6))
    sns.heatmap(
        correlation,
        annot=True,
        fmt=".2f",
        cmap="coolwarm",
        vmin=-1,
        vmax=1,
        square=True,
        linewidths=0.5,
        ax=ax,
    )
    ax.set_title("Iris feature correlation matrix")
    fig.tight_layout()
    plt.show()

    fig = plt.figure(figsize=(9, 7))
    ax = fig.add_subplot(111, projection="3d")
    for species in iris.target_names:
        group = data[data["species"] == species]
        ax.scatter(
            group[feature_names[0]],
            group[feature_names[2]],
            group[feature_names[3]],
            label=species,
            color=palette[species],
            alpha=0.75,
            s=35,
        )
    ax.set(
        title="Iris species in three-dimensional feature space",
        xlabel=feature_names[0],
        ylabel=feature_names[2],
        zlabel=feature_names[3],
    )
    ax.legend(title="Species")
    fig.tight_layout()
    plt.show()


if __name__ == "__main__":
    main()