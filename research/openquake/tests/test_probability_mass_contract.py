"""Mathematical contract tests for sparse weighted ensembles."""
import numpy


def weighted_quantile_inverted_cdf(values, weights, probability):
    order = numpy.argsort(values)
    ordered_values = numpy.asarray(values)[order]
    cumulative = numpy.cumsum(numpy.asarray(weights)[order])
    cumulative = cumulative / cumulative[-1]
    index = numpy.searchsorted(cumulative, probability, side="left")
    return ordered_values[min(index, len(ordered_values) - 1)]


def test_sparse_reconstruction_preserves_mean_and_variance():
    weights = numpy.array([0.25, 0.75])
    dense = numpy.array([0.0, 80.0])
    sparse_rlz_ids = numpy.array([1])
    sparse_values = numpy.array([80.0])

    reconstructed = numpy.zeros_like(weights)
    reconstructed[sparse_rlz_ids] = sparse_values

    numpy.testing.assert_array_equal(reconstructed, dense)
    assert numpy.average(reconstructed, weights=weights) == 60.0
    mean = numpy.average(dense, weights=weights)
    variance = numpy.average((dense - mean) ** 2, weights=weights)
    assert variance == 1200.0


def test_zero_mass_mixture_preserves_the_cdf():
    zero_mass = 0.25
    positive_values = numpy.array([80.0, 120.0])
    positive_weights = numpy.array([0.4, 0.6])
    full_values = numpy.concatenate(([0.0], positive_values))
    full_weights = numpy.concatenate((
        [zero_mass], (1.0 - zero_mass) * positive_weights))

    for threshold in (-1.0, 0.0, 50.0, 80.0, 100.0, 120.0, 130.0):
        full_cdf = full_weights[full_values <= threshold].sum()
        positive_cdf = positive_weights[
            positive_values <= threshold].sum()
        expected = (0.0 if threshold < 0.0 else
                    zero_mass + (1.0 - zero_mass) * positive_cdf)
        numpy.testing.assert_allclose(full_cdf, expected)


def test_inverse_cdf_quantile_retains_zero_atom():
    values = numpy.array([0.0, 80.0, 120.0])
    weights = numpy.array([0.25, 0.30, 0.45])

    assert weighted_quantile_inverted_cdf(values, weights, 0.20) == 0.0
    assert weighted_quantile_inverted_cdf(values, weights, 0.50) == 80.0
    assert weighted_quantile_inverted_cdf(values, weights, 0.95) == 120.0


def test_variance_bias_can_have_either_sign():
    zero_mass = 0.25
    for positive_values in (
            numpy.array([80.0]), numpy.array([1.0, 100.0])):
        positive_weights = numpy.full(
            len(positive_values), 1.0 / len(positive_values))
        full_values = numpy.concatenate(([0.0], positive_values))
        full_weights = numpy.concatenate((
            [zero_mass], (1.0 - zero_mass) * positive_weights))

        positive_mean = numpy.average(
            positive_values, weights=positive_weights)
        positive_variance = numpy.average(
            (positive_values - positive_mean) ** 2,
            weights=positive_weights)
        full_mean = numpy.average(full_values, weights=full_weights)
        full_variance = numpy.average(
            (full_values - full_mean) ** 2, weights=full_weights)
        expected_full_variance = (
            (1.0 - zero_mass) * positive_variance
            + zero_mass * (1.0 - zero_mass) * positive_mean ** 2)
        expected_difference = zero_mass * (
            positive_variance
            - (1.0 - zero_mass) * positive_mean ** 2)

        numpy.testing.assert_allclose(
            full_variance, expected_full_variance)
        numpy.testing.assert_allclose(
            positive_variance - full_variance, expected_difference)


def test_all_zero_ensemble_is_a_valid_distribution():
    values = numpy.zeros(4)
    weights = numpy.array([0.1, 0.2, 0.3, 0.4])
    assert numpy.average(values, weights=weights) == 0.0
    assert numpy.average(values ** 2, weights=weights) == 0.0
    assert weighted_quantile_inverted_cdf(values, weights, 0.95) == 0.0


def test_explicit_nan_is_not_an_implicit_zero():
    values = numpy.array([0.0, numpy.nan])
    weights = numpy.array([0.25, 0.75])
    assert numpy.isnan(numpy.average(values, weights=weights))

def test_renormalized_subset_estimates_the_conditional_mean():
    weights = numpy.array([0.25, 0.75])
    dense = numpy.array([0.0, 80.0])
    zero_mass = weights[0]
    full_mean = numpy.average(dense, weights=weights)
    conditional_mean = numpy.average(
        dense[1:], weights=weights[1:] / weights[1:].sum())

    assert full_mean == 60.0
    assert conditional_mean == 80.0
    numpy.testing.assert_allclose(
        (conditional_mean - full_mean) / full_mean,
        zero_mass / (1.0 - zero_mass))
